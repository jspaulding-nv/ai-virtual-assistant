"""Extract public answer text from completed model or graph events."""


def visible_answer(message):
    if isinstance(message, dict):
        role = message.get("type", message.get("role"))
        content = message.get("content", "")
        tools = message.get("tool_calls")
    else:
        role = getattr(message, "type", None)
        content = getattr(message, "content", "")
        tools = getattr(message, "tool_calls", None)
    if role not in ("ai", "AIMessageChunk", "assistant") or tools:
        return ""
    if isinstance(content, list):
        content = "".join(
            block.get("text", "") for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return content if isinstance(content, str) and content.strip() else ""


def completed_answer(event):
    output = event.get("data", {}).get("output")
    if event.get("event") == "on_chat_model_end" and "should_stream" in event.get("tags", []):
        return visible_answer(output)
    if event.get("event") == "on_chain_end" and not event.get("parent_ids"):
        if isinstance(output, dict) and output.get("messages"):
            return visible_answer(output["messages"][-1])
    return ""
