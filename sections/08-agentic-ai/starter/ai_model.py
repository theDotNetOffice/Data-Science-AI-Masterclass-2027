"""The file that talks to the AI model you chose in the .env file.

New in Section 8: chat. It sends a whole conversation and a list of tools, and the model can answer with a tool call.
"""
import json
import os
import urllib.request


def provider():
    name = os.getenv("AI_PROVIDER", "gemini").strip().lower()
    if name not in ("gemini", "ollama"):
        raise ValueError("AI_PROVIDER must be gemini or ollama")
    return name


def model_name():
    if provider() == "gemini":
        return os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    return os.getenv("OLLAMA_MODEL", "qwen3.5:4b")


# ---------- Ollama: a model on your own computer ----------

def open_ollama(question, address="/api/generate"):
    """Send one question to Ollama and return the open connection."""
    request = urllib.request.Request(
        os.getenv("OLLAMA_URL", "http://localhost:11434") + address,
        data=json.dumps({"model": model_name(), **question}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    # The first answer is slow, because the model is loaded into memory.
    return urllib.request.urlopen(request, timeout=1200)


def ollama_question(prompt, system, form, temperature, stream):
    question = {"prompt": prompt, "stream": stream, "think": False}
    if system:
        question["system"] = system
    if form:
        question["format"] = form.model_json_schema()
    if temperature is not None:
        question["options"] = {"temperature": temperature}
    return question


# ---------- Gemini: a model on the internet ----------

def gemini_question(prompt, system, form, temperature):
    from google import genai
    from google.genai import types

    config = types.GenerateContentConfig(system_instruction=system, temperature=temperature)
    if form:
        config.response_mime_type = "application/json"
        config.response_schema = form
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY")), {"model": model_name(), "contents": prompt, "config": config}


# ---------- What the rest of our app uses ----------

def ask(prompt, system=None, form=None, temperature=None):
    """The whole answer at once."""
    if provider() == "gemini":
        client, question = gemini_question(prompt, system, form, temperature)
        return client.models.generate_content(**question).text.strip()
    with open_ollama(ollama_question(prompt, system, form, temperature, stream=False)) as response:
        return json.loads(response.read())["response"].strip()


def ask_in_pieces(prompt, system=None, temperature=None):
    """The same answer, but every piece comes as soon as the model has written it."""
    if provider() == "gemini":
        client, question = gemini_question(prompt, system, None, temperature)
        for piece in client.models.generate_content_stream(**question):
            yield piece.text or ""
        return
    with open_ollama(ollama_question(prompt, system, None, temperature, stream=True)) as response:
        for line in response:
            yield json.loads(line)["response"]


# ---------- New in Section 8: a conversation with tools ----------

def chat(messages, tools=None, form=None, think=False):
    """Send the whole conversation. The answer is one new message: a text, or the wish to use a tool.

    With think, the model writes down its thoughts before every answer. That is slower, but often better.
    """
    if provider() == "gemini":
        return chat_with_gemini(messages, tools, form)
    if form:
        return fill_form(messages, form)
    question = {"messages": [clean(message) for message in messages], "stream": False, "think": think,
                "options": {"temperature": 0, "num_ctx": 4096}}
    if think:
        question["options"]["num_predict"] = 1500  # so that it cannot think forever
    if tools:
        question["tools"] = tools
    with open_ollama(question, "/api/chat") as response:
        answer = json.loads(response.read())
    message = {"role": "assistant", "content": answer["message"].get("content", "").strip()}
    if answer["message"].get("tool_calls"):
        message["tool_calls"] = [{"function": {"name": call["function"]["name"], "arguments": call["function"]["arguments"] or {}}}
                                 for call in answer["message"]["tool_calls"]]
    message["tokens"] = [answer.get("prompt_eval_count", 0), answer.get("eval_count", 0)]  # read and written
    return message


def fill_form(messages, form):
    """A form goes to the other address, /api/generate. Our Ollama forgets the form in /api/chat if the model does not think."""
    system, user = (message["content"] for message in messages)
    question = ollama_question(user, system, form, 0, stream=False)
    question["options"] |= {"num_ctx": 4096, "num_predict": 1500}
    with open_ollama(question) as response:
        answer = json.loads(response.read())
    return {"role": "assistant", "content": answer["response"].strip(),
            "tokens": [answer.get("prompt_eval_count", 0), answer.get("eval_count", 0)]}


def clean(message):
    """Our own remarks, for example the number of tokens, are not for the model."""
    return {name: value for name, value in message.items() if name in ("role", "content", "tool_calls", "tool_name")}


def chat_with_gemini(messages, tools, form):
    """The same for Gemini. It has other names for the same things."""
    from google import genai
    from google.genai import types

    system, contents = None, []
    for message in messages:
        if message["role"] == "system":
            system = message["content"]
        elif message.get("gemini"):  # an old answer goes back exactly as it came
            contents.append(types.Content.model_validate(message["gemini"]))
        elif message["role"] == "tool":
            part = types.Part.from_function_response(name=message["tool_name"], response={"result": message["content"]})
            contents.append(types.Content(role="user", parts=[part]))
        else:
            role = "model" if message["role"] == "assistant" else "user"
            contents.append(types.Content(role=role, parts=[types.Part(text=message["content"])]))
    config = types.GenerateContentConfig(system_instruction=system, temperature=0)
    if tools:
        config.tools = [types.Tool(function_declarations=[
            {"name": tool["function"]["name"], "description": tool["function"]["description"],
             "parameters_json_schema": tool["function"]["parameters"]} for tool in tools])]
        config.automatic_function_calling = types.AutomaticFunctionCallingConfig(disable=True)
    if form:
        config.response_mime_type, config.response_schema = "application/json", form
    answer = genai.Client(api_key=os.getenv("GEMINI_API_KEY")).models.generate_content(model=model_name(), contents=contents, config=config)
    content = answer.candidates[0].content
    message = {"role": "assistant", "content": "".join(part.text or "" for part in content.parts or [] if not part.thought).strip()}
    if answer.function_calls:
        message["tool_calls"] = [{"function": {"name": call.name, "arguments": call.args or {}}} for call in answer.function_calls]
    message["gemini"] = content.model_dump(mode="json", exclude_none=True)
    use = answer.usage_metadata
    message["tokens"] = [use.prompt_token_count or 0, (use.candidates_token_count or 0) + (use.thoughts_token_count or 0)]
    return message
