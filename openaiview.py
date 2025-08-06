"""
Pretty-print OpenAI Server-Sent Event streams (text/event-stream).

Usage:
    mitmproxy -s openai_sse_view.py --set store_streamed_bodies=true
"""

from mitmproxy import contentviews
import json

class OpenAISSE(contentviews.Contentview):
    # show up in the UI as "openai-sse"
    name = "openai-sse"
    # auto-select when the response has this MIME type
    content_types = ["text/event-stream"]
    # v12's highlighter supports yaml|xml|error|none. YAML is a superset of JSON.
    syntax_highlight: contentviews.SyntaxHighlight = "yaml"

    # -------- v12 API --------
    def prettify(self, data: bytes,
                 metadata: contentviews.Metadata) -> str:          # noqa: D401
        """Return a single pretty-printed string for the UI."""
        concatenated_content = []
        tool_calls = {}
        base_response = None
        usage_info = None
        finish_reason = None
        
        for block in data.split(b"\n\n"):        # SSE frames end with a blank line
            if not block or block.startswith(b":"):
                continue                         # skip keep-alive comments
            if not block.startswith(b"data:"):
                continue
            payload = block[5:].strip()          # drop leading "data:"
            if payload == b"[DONE]":             # OpenAI terminator
                continue
            try:
                obj = json.loads(payload)
                
                # Store base response structure from first chunk
                if base_response is None and "id" in obj:
                    base_response = {
                        "id": obj.get("id"),
                        "object": obj.get("object"),
                        "created": obj.get("created"),
                        "model": obj.get("model"),
                        "provider": obj.get("provider"),
                        "system_fingerprint": obj.get("system_fingerprint"),
                        "choices": []
                    }
                
                # Process choices
                if "choices" in obj and len(obj["choices"]) > 0:
                    choice = obj["choices"][0]
                    
                    # Extract content from delta
                    if "delta" in choice:
                        delta = choice["delta"]
                        
                        # Handle text content
                        if "content" in delta and delta["content"]:
                            concatenated_content.append(delta["content"])
                        
                        # Handle tool calls
                        if "tool_calls" in delta and delta["tool_calls"]:
                            for tool_call in delta["tool_calls"]:
                                idx = tool_call.get("index", 0)
                                
                                # Initialize tool call if not exists
                                if idx not in tool_calls:
                                    tool_calls[idx] = {
                                        "id": tool_call.get("id"),
                                        "type": tool_call.get("type"),
                                        "function": {
                                            "name": "",
                                            "arguments": ""
                                        }
                                    }
                                
                                # Update tool call data
                                if "id" in tool_call and tool_call["id"]:
                                    tool_calls[idx]["id"] = tool_call["id"]
                                if "type" in tool_call and tool_call["type"]:
                                    tool_calls[idx]["type"] = tool_call["type"]
                                if "function" in tool_call:
                                    func = tool_call["function"]
                                    if "name" in func and func["name"]:
                                        tool_calls[idx]["function"]["name"] = func["name"]
                                    if "arguments" in func:
                                        tool_calls[idx]["function"]["arguments"] += func["arguments"]
                    
                    # Capture finish reason
                    if "finish_reason" in choice and choice["finish_reason"]:
                        finish_reason = choice["finish_reason"]
                
                # Capture usage information if present
                if "usage" in obj:
                    usage_info = obj["usage"]
                    
            except Exception:
                continue
        
        # Build the complete response
        if base_response:
            # Construct the message
            message = {"role": "assistant"}
            
            # Add content if present
            if concatenated_content:
                message["content"] = "".join(concatenated_content)
            else:
                message["content"] = None
            
            # Add tool calls if present
            if tool_calls:
                message["tool_calls"] = list(tool_calls.values())
            
            # Add the choice
            base_response["choices"] = [{
                "index": 0,
                "message": message,
                "finish_reason": finish_reason
            }]
            
            # Add usage if present
            if usage_info:
                base_response["usage"] = usage_info
            
            # Return formatted JSON
            return json.dumps(base_response, indent=2, ensure_ascii=False)
        
        return "No valid OpenAI response found"

    # priority > 1 ⇒ auto-selected when Content-Type matches
    def render_priority(self, data: bytes, metadata: contentviews.Metadata = {}) -> float:
        # Only auto-select if this looks like an OpenAI SSE response
        # Check for OpenAI-specific SSE patterns
        if b"data: {" in data and (b'"object":"chat.completion.chunk"' in data or b'"choices":[' in data):
            return 2.0
        return 0.0

# Register with mitmproxy
contentviews.add(OpenAISSE)
