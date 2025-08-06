# mitmproxy OpenAI SSE View

A custom content view for [mitmproxy](https://mitmproxy.org/) that parses and reconstructs OpenAI Server-Sent Event (SSE) streams into readable JSON format.

## Purpose

When intercepting OpenAI API traffic (or OpenRouter, Azure OpenAI, etc.) with mitmproxy, the streaming responses appear as fragmented chunks that are difficult to read. This plugin automatically:

- Concatenates content chunks from streaming responses
- Reconstructs tool/function calls from fragments
- Displays the complete message in a clean JSON format
- Preserves metadata, usage information, and response structure

## Features

- **Automatic detection**: Only activates for OpenAI SSE response streams, not for requests
- **Content reconstruction**: Combines all content chunks into the complete message
- **Tool call support**: Properly reconstructs function calls with complete arguments
- **Clean output**: Presents the response as a single, formatted JSON object
- **Compatible with**: OpenAI, OpenRouter, Azure OpenAI, and other OpenAI-compatible APIs

## Installation

1. Download `openaiview.py` to your local machine
2. No additional dependencies required (uses mitmproxy's built-in libraries)

## Usage

### Basic usage with mitmproxy

```bash
mitmproxy -s openaiview.py --set store_streamed_bodies=true
```

### Reverse proxy mode (for OpenRouter)

```bash
mitmproxy -s openaiview.py --set store_streamed_bodies=true --mode reverse:https://openrouter.ai -p 8088
```

### With custom certificate (for HTTPS interception)

```bash
mitmproxy -s openaiview.py --set store_streamed_bodies=true --certs *=cert.pem
```

## Important Options

- `--set store_streamed_bodies=true` - **Required**: Enables mitmproxy to capture streaming response bodies
- `--mode reverse:https://[api-endpoint]` - Sets up reverse proxy for a specific API endpoint
- `-p [port]` - Specifies the proxy port (default: 8080)

## Example Output

### Before (Raw SSE chunks)
```
data: {"choices":[{"delta":{"content":"Hello"}}]}
data: {"choices":[{"delta":{"content":" world"}}]}
data: {"choices":[{"delta":{"content":"!"}}]}
```

### After (Reconstructed response)
```json
{
  "id": "chatcmpl-123",
  "object": "chat.completion",
  "created": 1234567890,
  "model": "gpt-4",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "Hello world!"
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 3,
    "total_tokens": 13
  }
}
```

## Supported Response Types

- Text content responses
- Tool/function call responses
- Mixed content and tool call responses
- Responses with usage information

## How It Works

1. The plugin registers a custom content view in mitmproxy
2. It detects OpenAI SSE responses by checking for specific patterns
3. Parses each SSE chunk and extracts the delta content
4. Reconstructs the complete message, tool calls, and metadata
5. Formats everything as a clean JSON object

## Troubleshooting

### Content view not appearing
- Ensure you're using `--set store_streamed_bodies=true`
- Check that the response Content-Type is `text/event-stream`
- Verify the response contains OpenAI-formatted SSE data

### Incomplete responses
- Some very long responses might be truncated by mitmproxy's limits
- Check mitmproxy's `--set stream_large_bodies` option for very large streams

## License

MIT License - feel free to use and modify as needed.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## Author

Created for easier debugging and monitoring of OpenAI API interactions through mitmproxy.