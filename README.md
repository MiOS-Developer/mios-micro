---
license: apache-2.0
base_model: Qwen/Qwen2.5-Coder-1.5B-Instruct
base_model_relation: quantized
datasets:
  - mios-micro-sft
library_name: gguf
language:
  - en
pipeline_tag: text-generation
tags:
  - gguf
  - llama.cpp
  - modelpack
---

# MiOS-Micro (1.5B)

**A resident miniature AI model and OCI distribution toolkit for [MiOS](https://github.com/MiOS-Developer/MiOS).**

MiOS-Micro is designed to handle frequent, narrowly defined system requests locally, leaving longer reasoning and larger tasks to other inference lanes. It combines a compact language model, an OpenAI-compatible inference service, a MiOS-specific synthetic training corpus, and reproducible model packaging.

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![OCI Artifact](https://img.shields.io/badge/OCI-ghcr.io%2Fmios--dev%2Fmios--micro-green.svg)](https://github.com/mios-dev/mios-micro/pkgs/container/mios-micro)
[![OpenAI compatible API](https://img.shields.io/badge/API-OpenAI%20%2Fv1-purple.svg)](https://github.com/ggml-org/llama.cpp/tree/master/tools/server)

## Designed for MiOS

| Capability | Intended workload |
| --- | --- |
| **System command synthesis** | Translate administrative intent into MiOS and Linux commands. |
| **Journal triage** | Classify systemd, bootc and other system messages into structured information. |
| **Intent and capability routing** | Identify the appropriate MiOS verb or capability to handle a request. |
| **Function calling** | Produce structured OpenAI-format tool calls and argument objects. |

The resident model is intended for focused background assistance and agent routing, not general-purpose reasoning or unattended execution of arbitrary commands. Consumers must validate generated commands and tool arguments before execution.

## Model and inference architecture

| Property | Specification |
| --- | --- |
| Base model | [Qwen2.5-Coder-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct) |
| Model family | 1.5B-class, decoder-only instruction model |
| Runtime weights | [Upstream Qwen GGUF](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF), Q4_K_M |
| Weight selection | Exact filename, upstream revision and SHA-256 in [pyproject.toml](pyproject.toml) |
| Runtime engine | [llama.cpp](https://github.com/ggml-org/llama.cpp) server |
| Configured context | 8,192 tokens, single parallel slot, quantized KV cache |
| Wire format | OpenAI-compatible `/v1/chat/completions` |
| Default container port | 8500 |
| Licence | Apache-2.0 |

The runtime image contains a pinned, quantized **upstream** model. The separate fine-tuning and conversion tools allow developers to adapt compatible weights for MiOS-specific workloads; the supplied artifact does not claim those adaptations have already been incorporated. Memory use, inference time and output quality depend on the hardware, context length and model in use.

## Run locally

For a published runtime image, use Podman (or a compatible OCI runtime). Bind the service to loopback unless an authenticated network gateway is intentionally configured.

~~~bash
podman run -d --name mios-micro \
  -p 127.0.0.1:8500:8500 \
  ghcr.io/mios-dev/mios-micro:1.5b

curl -fsS http://127.0.0.1:8500/v1/models
~~~

The image is built by [Containerfile](Containerfile). Check available registry tags before deployment; a repository's packaging workflow alone does not guarantee that a particular artifact has been published.

### OpenAI-compatible API

For example, ask the server to classify a journal message. Use the actual model identifier returned by the server (requires curl and jq):

~~~bash
MODEL=$(curl -fsS http://127.0.0.1:8500/v1/models | jq -r '.data[0].id')

jq -n --arg model "$MODEL" '{
  model: $model,
  messages: [
    {role: "system", content: "Classify the journal message as JSON with severity, subsystem, root_cause, actionable and recommended_action."},
    {role: "user", content: "bootc: composefs digest verification failed"}
  ],
  response_format: {type: "json_object"}
}' | curl -fsS http://127.0.0.1:8500/v1/chat/completions \
  -H 'Content-Type: application/json' --data-binary @-
~~~

The response is model-generated advice, not a verified diagnosis or a command to execute.

## ModelPack and distribution

The [OCI packaging workflow](.github/workflows/package-oci.yml) builds the runtime image from the pinned, checksum-verified GGUF and attaches a companion [CNCF ModelPack](https://github.com/modelpack/model-spec) artifact to its digest. It defines keyless cosign signing and signature/referrer verification during packaging.

| Artifact | Registry reference |
| --- | --- |
| Runtime image | `ghcr.io/mios-dev/mios-micro:1.5b` |
| Model artifact | `ghcr.io/mios-dev/mios-micro:1.5b-modelpack` |

With [ORAS](https://oras.land/) installed and a published tag available:

~~~bash
oras discover --artifact-type application/vnd.cncf.model.manifest.v1+json \
  ghcr.io/mios-dev/mios-micro:1.5b
oras pull ghcr.io/mios-dev/mios-micro:1.5b-modelpack
~~~

The package describes the model weights, synthetic training dataset, model card and dataset card through [Kitfile](Kitfile) and the packaging code. MiOS owns the system-wide inference integration and deployment policy; this project owns the model-specific runtime and toolkit.

## Four-pillar training corpus

The [dataset generator](src/mios_micro/dataset.py) builds synthetic, reproducible JSONL examples in the OpenAI chat format, with tool-call records where appropriate.

| Pillar | Target share |
| --- | ---: |
| CLI synthesis | 35% |
| Log triage | 25% |
| Intent routing | 25% |
| Function calling | 15% |

The [dataset card](docs/dataset-card.md) documents the seeds, composition, limitations and licence. The corpus uses in-repository examples rather than personal data or live user logs and is not a held-out benchmark.

## Development and adaptation

Use Python 3.10+ with the dependencies defined in [pyproject.toml](pyproject.toml), or open the repository's [MiOS development container](.devcontainer/devcontainer.json) in a compatible development environment.

~~~bash
git clone https://github.com/MiOS-Developer/mios-micro.git
cd mios-micro
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'

mios-micro-dataset --out /tmp/mios-micro-sft.jsonl --stats
mios-micro-train --dataset /tmp/mios-micro-sft.jsonl \
  --output-dir ./output --dry-run
~~~

The toolkit exposes four commands:

- `mios-micro-dataset` — generate the synthetic JSONL corpus.
- `mios-micro-train` — supervised fine-tuning with TRL and PEFT/LoRA; remove `--dry-run` to start training after checking dependencies, accelerators and storage.
- `mios-micro-convert` — convert supported Hugging Face-format weights to GGUF and quantize them; requires compatible llama.cpp conversion tools and `llama-quantize`. Prepare compatible model weights before conversion.
- `mios-micro-eval` — evaluate a running OpenAI-compatible endpoint, including structured output, invalid-intent rejection and measured latency.

~~~bash
# Show supported conversion and evaluation options.
mios-micro-convert --help
mios-micro-eval --help

# Evaluate an active local runtime using its advertised model identifier.
MODEL=$(curl -fsS http://127.0.0.1:8500/v1/models | jq -r '.data[0].id')
mios-micro-eval --endpoint http://127.0.0.1:8500 --model "$MODEL"
~~~

## Resources and licence

- [MiOS operating system](https://github.com/MiOS-Developer/MiOS)
- [Model specification and pins](pyproject.toml)
- [Dataset card](docs/dataset-card.md)
- [Runtime definition](Containerfile)
- [Artifact packaging](.github/workflows/package-oci.yml)

Maintained by the MiOS Core Team. Distributed under the [Apache License 2.0](LICENSE).
