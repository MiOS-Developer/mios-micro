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

# MiOS-Micro

MiOS-Micro is the lightweight local AI model and packaging toolkit for [MiOS](https://github.com/MiOS-Developer/MiOS), the Fedora-based bootc/OCI agentic operating system. Designed for resident inference, it handles narrow, routine system workloads without requiring a larger reasoning model for every request.

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![OCI Artifact](https://img.shields.io/badge/OCI-ghcr.io%2Fmios--dev%2Fmios--micro-green.svg)](https://github.com/mios-dev/mios-micro/pkgs/container/mios-micro)

## Designed for MiOS

- **System assistance:** translate administrative intent into MiOS and Linux commands.
- **Event triage:** classify journal and system messages into structured information.
- **Intent routing:** help select the appropriate MiOS capability or verb.
- **Tool calling:** use OpenAI-compatible JSON and function-call formats.

## Model and runtime

The runtime image uses a pinned **Qwen2.5-Coder-1.5B-Instruct** model in Q4_K_M GGUF format, served by llama.cpp through an OpenAI-compatible chat-completions endpoint. The supplied model is a quantized upstream model; the repository also provides dataset generation, fine-tuning, GGUF conversion and evaluation tools for MiOS-specific operational tasks.

The packaging workflow builds an OCI runtime image and a companion [CNCF ModelPack](https://github.com/modelpack/model-spec) artifact containing model weights, the synthetic training dataset and model documentation.

| Artifact | Registry reference |
| --- | --- |
| Runtime image | `ghcr.io/mios-dev/mios-micro:1.5b` |
| ModelPack | `ghcr.io/mios-dev/mios-micro:1.5b-modelpack` |

See the [dataset card](docs/dataset-card.md) for the training corpus and its intended uses.

## License

[Apache License 2.0](LICENSE).
