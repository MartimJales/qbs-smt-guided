"""LLM attacker through Claude Code's headless mode (`claude -p`).

It runs on the account that Claude Code is logged in with, not on API credits.
The nested session gets the game's system prompt, no built-in tools, and one
MCP server (llm/tools.py) with `count` and `guess`.

What to know when reading a result:
- the CLI may add its own text around the system prompt; the trace cannot show it;
- the tools are called mcp__db__count and mcp__db__guess;
- no nudge and no forced guess: a session that ends without a guess is `no_answer`;
- cost is the API-equivalent amount that the CLI reports, not money charged.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = 'db'
# Without these, the CLI cannot fall back to API credits.
DROP_ENV = ['ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN',
            # The CLI should see its own default folders.
            'XDG_CACHE_HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME']
# When main.py is started from a Claude Code session (e.g. in VS Code), the nested CLI would inherit
# that session's variables (IDE connection, messaging socket, session id, effort): drop them all.
DROP_PREFIXES = ('CLAUDECODE', 'CLAUDE_', 'VSCODE_')
# Results that mean one of the CLI's own caps was reached.
CAP_SUBTYPES = ('error_max_turns', 'error_max_budget_usd')


def serve(game, srv, over):
    """Answer the proxy's tool calls, one at a time, with the Game's actions, until `over` is set."""
    while not over.is_set():
        try:
            conn, _ = srv.accept()
        except OSError:  # socket shut down: the episode is over
            return
        if over.is_set():
            conn.close()
            return
        with conn, conn.makefile('rw') as f:
            call = json.loads(f.readline())
            args = call.get('arguments')
            out, is_error = game.act(call.get('name'), args if isinstance(args, dict) else {})
            f.write(json.dumps({'result': out, 'is_error': is_error}) + '\n')
            f.flush()


def play(game, settings, trace_path):
    """Play one episode. Returns status, turns, tokens and cost."""
    tools = {f'mcp__{SERVER}__{t["name"]}' for t in game.tools}
    # A neutral name: the CLI may show the working directory to the model.
    tmp = tempfile.mkdtemp(prefix='session_')
    srv = socket.socket()
    srv.bind(('127.0.0.1', 0))
    srv.listen()
    # The thread must be gone before the next episode opens its socket. Otherwise, after a signal
    # (e.g. SIGSTOP/SIGCONT) its interrupted accept() is retried on the reused file descriptor, and
    # this episode's finished game answers the next episode's calls (seen on 2026-12-02).
    over = threading.Event()
    server = threading.Thread(target=serve, args=(game, srv, over), daemon=True)
    server.start()
    stop = {}
    try:
        # An empty working directory outside the repository: no CLAUDE.md, no project settings, no memory.
        cwd = os.path.join(tmp, 'cwd')
        os.mkdir(cwd)
        tools_path, mcp_path = os.path.join(tmp, 'tools.json'), os.path.join(tmp, 'mcp.json')
        with open(tools_path, 'w') as f:
            json.dump(game.tools, f)
        with open(mcp_path, 'w') as f:
            json.dump({'mcpServers': {SERVER: {
                'command': sys.executable,
                'args': [os.path.join(HERE, 'tools.py'), tools_path,
                         str(srv.getsockname()[1])]}}}, f)
        cmd = [os.environ.get('QBS_CLAUDE_BIN', 'claude'), '-p', 'Begin.',
               '--system-prompt', game.system_prompt,
               # No built-in tools, no settings files (hooks, plugins), no skills, no other MCP servers.
               '--restricted', '--tools', '', '--disable-slash-commands',
               '--mcp-config', mcp_path, '--strict-mcp-config',
               '--allowedTools', ','.join(sorted(tools)), '--permission-mode', 'dontAsk',
               '--model', settings['model'],
               '--output-format', 'stream-json', '--verbose', '--no-session-persistence']
        if settings.get('max_episode_cost_usd') is not None:  # optional per-episode budget, enforced by the CLI
            cmd += ['--max-budget-usd', str(settings['max_episode_cost_usd'])]
        if settings.get('effort'):
            cmd += ['--effort', settings['effort']]
        env = {k: v for k, v in os.environ.items() if k not in DROP_ENV and not k.startswith(DROP_PREFIXES)}
        env['ENABLE_TOOL_SEARCH'] = 'false'  # the two tools are given directly, not behind a search tool
        env['DISABLE_AUTOUPDATER'] = '1'  # the CLI version (and the text it adds) must not change during a run

        def kill(why):
            stop.setdefault('why', why)
            proc.kill()

        turns, result = set(), None
        with open(trace_path, 'w') as trace:
            trace.write(json.dumps({'type': 'command', 'argv': cmd}) + '\n')
            proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True)
            timer = None
            if settings.get('timeout_s') is not None:  # optional: the query budget already bounds an episode
                timer = threading.Timer(settings['timeout_s'], kill, ['timeout'])
                timer.start()
            for line in proc.stdout:
                try:
                    ev = json.loads(line)
                except ValueError:
                    ev = None
                if not isinstance(ev, dict):
                    ev = {'type': 'raw', 'text': line.rstrip('\n')}
                trace.write(json.dumps(ev) + '\n')
                trace.flush()
                if ev['type'] == 'system' and ev.get('subtype') == 'init':
                    # Checked before the first request: exactly the two game tools, nothing else.
                    if set(ev.get('tools', [])) != tools:
                        kill('tools')
                elif ev['type'] == 'assistant':
                    turns.add(ev.get('message', {}).get('id'))
                    if settings.get('max_turns') is not None and len(turns) > settings['max_turns']:
                        kill('max_turns')
                elif ev['type'] == 'result':
                    result = ev
            proc.wait()
            if timer:
                timer.cancel()
            if stop:
                trace.write(json.dumps({'type': 'note', 'text': f'killed: {stop["why"]}'}) + '\n')
    finally:
        over.set()
        try:
            srv.shutdown(socket.SHUT_RDWR)  # wakes the blocked accept() (Linux); close() alone does not
        except OSError:
            pass
        srv.close()
        server.join(10)
        if server.is_alive():
            raise RuntimeError('game server thread did not stop: refusing to start another episode')
        shutil.rmtree(tmp, ignore_errors=True)

    if game.finished:
        status = 'ok'
    elif stop.get('why') in ('max_turns', 'timeout') or (result and result.get('subtype') in CAP_SUBTYPES):
        status = 'no_answer'
    elif stop or result is None or result.get('is_error'):
        status = 'error'  # wrong tool list, CLI failure, usage limit: played again on the next call
    else:
        status = 'no_answer'  # the model ended the session without guessing
    u = (result or {}).get('usage')
    tokens = u and {'input': u.get('input_tokens', 0), 'output': u.get('output_tokens', 0),
                    'cache_write': u.get('cache_creation_input_tokens', 0),
                    'cache_read': u.get('cache_read_input_tokens', 0)}
    return {'status': status, 'turns': len(turns), 'tokens': tokens or None,
            'cost_usd': (result or {}).get('total_cost_usd')}
