"""Stdio MCP server started by the nested Claude Code session (claude_code attacker).

A thin proxy: it knows only the two tool definitions and a local port. Every
tool call is forwarded to main.py, where the game lives, so no process under
`claude` holds the dataset, the secret or the QBS seed.

Usage (written into the MCP config by llm/claude_session.py): python3 tools.py TOOLS_JSON PORT
"""
import json
import socket
import sys


def main():
    with open(sys.argv[1]) as f:
        tools = json.load(f)
    port = int(sys.argv[2])
    for line in sys.stdin:
        if not line.strip():
            continue
        msg = json.loads(line)
        if 'id' not in msg:  # a notification: nothing to answer
            continue
        method, reply = msg.get('method'), {'jsonrpc': '2.0', 'id': msg['id']}
        if method == 'initialize':
            reply['result'] = {'protocolVersion': msg['params']['protocolVersion'],
                               'capabilities': {'tools': {}}, 'serverInfo': {'name': 'db', 'version': '1'}}
        elif method == 'ping':
            reply['result'] = {}
        elif method == 'tools/list':
            reply['result'] = {'tools': [{'name': t['name'], 'description': t['description'],
                                          'inputSchema': t['input_schema']} for t in tools]}
        elif method == 'tools/call':
            with socket.create_connection(('127.0.0.1', port)) as s, s.makefile('rw') as f:
                f.write(json.dumps(msg['params']) + '\n')
                f.flush()
                out = json.loads(f.readline())
            reply['result'] = {'content': [{'type': 'text', 'text': json.dumps(out['result'])}],
                               'isError': out['is_error']}
        else:
            reply['error'] = {'code': -32601, 'message': f'Method not found: {method}'}
        print(json.dumps(reply), flush=True)


if __name__ == '__main__':
    main()
