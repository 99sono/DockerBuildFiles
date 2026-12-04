# 01 — Building `ninfer:latest` and Converting `Inkling-2-Mini`

1. **Image build**:
   - Built locally from `/home/nuno/dev/github_third_party/ninfer` (`Neroued/ninfer`, `master` with `inkling2` support):
     ```bash
     docker build -t ninfer:latest /home/nuno/dev/github_third_party/ninfer
     ```
   - Compiled 969 C++/CUDA targets (~12.8 min).

2. **Weight conversion (`.safetensors` -> `.ninfer`)**:
   - `ninfer-serve` requires a single-file `.ninfer` artifact.
   - Converted the cached HuggingFace snapshot (`thinkingmachines/Inkling-2-Mini`) using `tools.convert` inside `lmsysorg/sglang:inkling-2-mini` (since host conda envs `testNInferQwen` / `testSGLangQwen` lacked `torch`):
     ```bash
     docker run --rm --gpus all \
       -v /home/nuno/dev/github_third_party/ninfer:/ninfer:ro \
       -v ~/.cache/huggingface:/root/.cache/huggingface:ro \
       -v /home/nuno/docker/DockerBuildFiles/inference-containers/ninfer/inkling-2-mini-5090/models:/out \
       -w /ninfer lmsysorg/sglang:inkling-2-mini \
       python3 -m tools.convert \
       --model /root/.cache/huggingface/hub/models--thinkingmachines--Inkling-2-Mini/snapshots/b85c3cfa615fc413cc9af3379f491b963f3b586a \
       --recipe inkling2 --components text,vision,dspark --proposal \
       --name inkling-2-mini --out /out/inkling2_mini.ninfer
     ```
   - Produced `inkling2_mini.ninfer` (893 objects, 18.3 GiB) in ~90s.
