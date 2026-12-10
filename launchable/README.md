# Brev Launchable Lab Guide

This guide walks you through starting the no-GPU NVIDIA Brev Launchable for the AI Virtual Assistant lab. The Launchable uses NVIDIA-hosted NIMs, public GHCR app images, and CPU Milvus, so you do not need a GPU or an NGC Docker key.

Launch the lab here: [no-GPU hosted NIM Launchable](https://brev.nvidia.com/launchable/deploy/now?launchableID=env-3EaHIlKihPRosy0rT4yIDXfLMol).

You will need an NVIDIA API key for hosted NIM inference. You will enter it inside Jupyter after the VM starts.

## Hosted Model Update (December 10, 2026)

The lab remains CPU-only. Inference runs on NVIDIA-hosted GPUs using these replacements:

| Function | Hosted model |
| --- | --- |
| Generation and tool calling | `nvidia/nemotron-3.5-lightning-30b-a3b` |
| Query and document embeddings | `nvidia/nemotron-3.5-embed-1b` (2,048 dimensions) |
| Reranking | `nvidia/nemotron-3.5-rerank-1b` |

The previous Nemotron 3 Nano and Llama Nemotron Embed/Rerank v2 endpoints are deprecated. The notebook and startup script explicitly select the replacements and run inference checks before pulling images. The checks use your API key and consume a small amount of inference quota.

The prebuilt app images pin `langchain-nvidia-ai-endpoints==0.3.18`. That client does not know the new reranker's endpoint and otherwise sends requests to `/v1/ranking`, which returns 404. The Launchable Compose override mounts `launchable/compat/sitecustomize.py` read-only into the model-consuming services. It uses the client's public `register_model` API to select the documented reranking endpoint and register Lightning's tool support; no image rebuild is needed.

The compatibility module also defaults Lightning requests to `enable_thinking=false` so the lab's short generation budget is spent on visible answers. This uses the pinned client's payload method because that version has no constructor option for default chat-template parameters. Other models and explicit caller choices are preserved. The override mounts the updated agent response handler and helper into the prebuilt agent image to recover completed answers when token-stream events contain no text. The preflight tests visible answer generation as well as tool calling.

Use a fresh lab VM when migrating from the previous embedding model, then run ingestion again. Existing Milvus collections contain incompatible vectors. Even models with equal vector dimensions require re-ingestion when the embedding model changes.

Model settings can be overridden with `APP_LLM_MODELNAME`, `APP_EMBEDDINGS_MODELNAME`, `APP_EMBEDDINGS_DIMENSIONS`, and `APP_RANKING_MODELNAME` before generating `.env.launchable`. An explicitly empty `APP_RANKING_MODELNAME` disables reranking. The compatibility registration is specific to Nemotron 3.5 Rerank 1B; another reranker must also be supported by the client.

Model pages: [Lightning](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b), [Embed 1B](https://build.nvidia.com/nvidia/nemotron-3_5-embed-1b), [Rerank 1B](https://build.nvidia.com/nvidia/nemotron-3_5-rerank-1b).

## Brev Overview Loading And Launchable Settings

On December 10, 2026, the direct raw lab README returned HTTP 200, while the markdown proxy used by Brev's public web app (`https://us-central1-brev-testing-1.cloudfunctions.net/cors-proxy`) returned HTTP 404. This is a Brev remote-content loading failure; changing Markdown syntax cannot repair the proxy.

Use this direct guide link while Brev's Overview loader is unavailable:

https://github.com/jspaulding-nv/ai-virtual-assistant/blob/nemotron3-milvus-cpu/launchable/README.md

When updating the Launchable in Brev, retain the CPU VM (8 CPUs, 32 GiB RAM) and ports `8889` (Jupyter) and `3001` (UI). Keep these repository settings:

- Repository: `https://github.com/jspaulding-nv/ai-virtual-assistant.git`
- Branch: `nemotron3-milvus-cpu`
- Startup script: `launchable/startup.sh`
- Overview Markdown URL, if separately configurable: `https://raw.githubusercontent.com/jspaulding-nv/ai-virtual-assistant/nemotron3-milvus-cpu/launchable/README.md`

Brev's current public renderer derives `/main/README.md` for repository links. A branch/directory GitHub URL alone does not reliably select this lab guide. A direct raw Markdown URL selects the correct file, but still depends on Brev repairing its proxy.

Suggested plain-text Launchable description (includes the guide even when the Overview fails):

```text
Run the AI Virtual Assistant lab on a CPU-only VM with NVIDIA-hosted Nemotron 3.5 Lightning, Embed 1B, and Rerank 1B, plus CPU Milvus. An NVIDIA API key is required. Open Jupyter on port 8889, run the lab notebook, then open the UI on port 3001. Lab guide: https://github.com/jspaulding-nv/ai-virtual-assistant/blob/nemotron3-milvus-cpu/launchable/README.md
```

## 1. Wait For The Launchable

After clicking **Deploy Launchable**, wait until the instance page shows:

- **Running** in the top status area
- **VM Mode** with a green **Built** tag
- **script** with a green **Completed** tag

The startup script prepares Docker, JupyterLab, and the repository. It does not start the Docker Compose app until you enter your NVIDIA API key in the notebook.

## 2. Open Jupyter

Use either path:

- Click the green **jupyter** button if Brev shows one.
- Or scroll to **Using Secure Links** and open the shareable URL for port `8889`. The port health should show **Healthy**.

Jupyter should open directly to the Brev lab notebook:

```text
ai_virtual_assistant_notebook.ipynb
```

If Jupyter opens to the launcher instead, open the file browser and select:

```text
ai_virtual_assistant_notebook.ipynb
```

## 3. Deploy The App From The Notebook

Run the cells in `ai_virtual_assistant_notebook.ipynb` from top to bottom.

The first cell asks for your `NVIDIA_API_KEY`. Paste your NVIDIA hosted NIM API key when prompted.

The notebook then:

- Writes `.env.launchable` locally on the VM
- Validates Docker Compose is using the replacement hosted models and CPU Milvus
- Tests generation/tool calling, query/document embeddings, and reranking before pulling images
- Pulls the public GHCR app images
- Starts Docker Compose with `--no-build`
- Downloads the sample manuals for the ingestion notebook

The Docker cell may take several minutes on a fresh VM while images are pulled and containers start. Full Docker output is written to:

```text
logs/ai_virtual_assistant_brev.log
```

To watch progress, open a Jupyter terminal and run:

```bash
tail -f ~/ai-virtual-assistant/logs/ai_virtual_assistant_brev.log
```

## 4. Open The Sample UI

After the deploy notebook starts the services, return to the Brev instance page and scroll to **Using Secure Links**.

Open the shareable URL for port `3001` when its health shows **Healthy**. This opens the sample AI Virtual Assistant UI.

If port `3001` is not healthy yet, wait another minute and refresh the Brev page. The app containers may still be starting.

## 5. Ingest The Sample Data

Before asking data-backed questions in the UI, run:

```text
notebooks/ingest_data.ipynb
```

This loads:

- Product manuals and FAQs into Milvus
- Structured customer/order data into Postgres

After ingestion finishes, return to the UI on port `3001` and try the suggested customer-service questions.

## Troubleshooting

### Jupyter Opens To The Launcher

Open this notebook manually:

```text
ai_virtual_assistant_notebook.ipynb
```

### A Notebook Cell Shows `[*]` For A Long Time

The cell is still running. For Docker deploy progress, open a Jupyter terminal and run:

```bash
tail -f ~/ai-virtual-assistant/logs/ai_virtual_assistant_brev.log
```

### The UI Link Is Not Healthy

In a Jupyter terminal, check container status:

```bash
cd ~/ai-virtual-assistant
docker compose --env-file .env.launchable \
  -f deploy/compose/docker-compose.yaml \
  -f deploy/compose/docker-compose.launchable.yaml \
  -f deploy/compose/docker-compose.ghcr.yaml ps
```

If containers are still starting, wait and refresh the Brev **Using Secure Links** section.

### Hosted Inference Preflight Fails

Run the check again without pulling or starting containers:

```bash
cd ~/ai-virtual-assistant
python3 launchable/check_endpoints.py --env-file .env.launchable
```

HTTP 401/403 indicates a key or access issue, 404 can indicate a retired endpoint, and 429 indicates rate limits or quota. Network failures and server errors can be temporary. Correct the settings in the notebook environment and rerun the environment-file cell before retrying deployment. Do not paste `.env.launchable` or rendered Compose output into support requests; they contain your API key.

### Startup Fails While Installing Python Packages

The bootstrap installs JupyterLab and notebook helpers into `~/.venvs/aiva-launchable`, isolated from Ubuntu's preinstalled Python packages. It updates pip separately and registers the notebook kernel with that environment. It does not install the full Jupyter metapackage or upgrade the VM's user/system Python packages.

If Brev's log view ends at `Installing collected packages`, that line alone does not identify the failure. Read the full startup log from the VM terminal:

```bash
tail -n 50 ~/launchable-startup.log
```

The script logs the failing line and exit status for unhandled command failures. Jupyter's separate runtime log is `~/jupyterlab.log`.

### Brev Shows A Red Script Badge

The bootstrap starts Jupyter as the `aiva-jupyter.service` systemd service on the Ubuntu VM, waits for an HTTP 200 from port `8889`, and closes its logging process before exiting. A missing NVIDIA API key is an expected notebook step and exits successfully. Repository, Jupyter, and app startup errors still produce a failing exit status.

The final startup log line records `Launchable startup exit status: 0` on success. If Brev still marks a fresh deployment as failed with this line present, inspect the configured Brev startup command and its runner logs; this line records the repository script's status, not the surrounding Brev job's status. A previous instance's failed badge may remain after a manual recovery.

For Jupyter service diagnostics:

```bash
sudo systemctl status aiva-jupyter.service --no-pager
tail -n 80 ~/jupyterlab.log
```

### The Chat Answer Is Blank

Use the Launchable Compose override when recreating services. It applies the Lightning generation settings and the agent response handler that recovers completed answers if no visible tokens were streamed. If the model produces no visible answer at all, the agent now logs the completion reason and returns a fallback rather than silently saving an empty answer. Reasoning text is never used as the public answer.

After pulling updated repository files on an existing lab VM, recreate the affected services without rebuilding images or removing stored data:

```bash
cd ~/ai-virtual-assistant
git pull --ff-only origin nemotron3-milvus-cpu
docker compose --env-file .env.launchable \
  -f deploy/compose/docker-compose.yaml \
  -f deploy/compose/docker-compose.launchable.yaml \
  -f deploy/compose/docker-compose.ghcr.yaml \
  up -d --no-deps --no-build --force-recreate \
  agent-chain-server unstructured-retriever structured-retriever analytics-server
```

Start a fresh UI session after the services are ready. If the problem persists, collect `docker logs --since 5m agent-chain-server`; answer completions log `finish_reason` and `visible_chars` without logging private reasoning.

### Do Not Use The Local NIM Profile

This lab path uses NVIDIA-hosted NIMs and public GHCR images. Do not start Compose with `--profile local-nim`; that profile is for self-hosted NIMs and requires GPUs.
