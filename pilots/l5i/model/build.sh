#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
export PIP_DISABLE_PIP_VERSION_CHECK=1 CC=gcc CXX=g++ CMAKE_BUILD_PARALLEL_LEVEL=4
export CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON -DGGML_OPENMP=ON -DGGML_CUDA=OFF -DGGML_CCACHE=OFF -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DGGML_AVX512=ON -DGGML_AVX512_VNNI=ON -DGGML_AVX512_VBMI=ON -DGGML_AVX512_BF16=ON"
mkdir -p bin
python -m pip wheel --no-cache-dir --no-deps --no-build-isolation --no-binary=llama-cpp-python "https://files.pythonhosted.org/packages/e4/b4/c8cd17629ced0b9644a71d399a91145aedef109c0333443bef015e45b704/llama_cpp_python-0.3.16.tar.gz#sha256=34ed0f9bd9431af045bb63d9324ae620ad0536653740e9bb163a2e1fcb973be6" -w bin -v
python -m pip install --no-deps bin/llama_cpp_python-0.3.16-*.whl
python -c 'import llama_cpp;print(llama_cpp.__version__); assert llama_cpp.__version__=="0.3.16"'
