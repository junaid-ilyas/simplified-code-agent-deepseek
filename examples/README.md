# Sample agent runs

This folder holds real output produced by `CodeAgent.exe` using `deepseek-v4-pro`, so reviewers
can inspect generated code without spending API credits.

To add a run:

1. Run the agent with the output folder set to `generated_project/` (the default).
2. Copy the result here, leaving out dependency folders:

   ```powershell
   robocopy generated_project examples\space_fractions_run /E /XD node_modules .venv __pycache__
   ```

3. Commit the folder. Include `.agent_logs/transcript.jsonl`: it records every model turn,
   its reasoning, each tool call and the token usage.
