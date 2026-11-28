# epicare-ai

arq worker that runs advisory AI tasks (EEG seizure detection, DRE risk,
pre-visit summary). It has no HTTP interface: the API enqueues jobs on the
`epicare:queue:ai` Redis queue and reads results back.

```bash
uv sync
uv run arq epicare_ai.worker.WorkerSettings
uv run pytest
```
