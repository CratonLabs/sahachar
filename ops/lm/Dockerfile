# The embedded language model (ADR 0007): llama.cpp's server with one model's weights.
# Everything is downloaded at build time and checked against a recorded SHA-256. Nothing
# is fetched at run time. The pins live in ops/lm/models.json; `./mk lm-build` reads them.
FROM docker.io/library/ubuntu:24.04 AS fetch
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
ARG LLAMA_RELEASE
ARG LLAMA_ASSET
ARG LLAMA_SHA256=""
RUN curl -fsSL -o /tmp/llama.tar.gz \
      "https://github.com/ggml-org/llama.cpp/releases/download/${LLAMA_RELEASE}/${LLAMA_ASSET}" \
    && sha256sum /tmp/llama.tar.gz | tee /llama.sha256 \
    && { [ -z "$LLAMA_SHA256" ] || echo "$LLAMA_SHA256  /tmp/llama.tar.gz" | sha256sum -c -; } \
    && mkdir /opt/llama && tar -xzf /tmp/llama.tar.gz -C /opt/llama --strip-components=1 \
    && rm /tmp/llama.tar.gz
ARG MODEL_REPO
ARG MODEL_FILE
ARG MODEL_REVISION
ARG MODEL_SHA256
RUN mkdir /models \
    && curl -fL --retry 3 -o /models/model.gguf \
      "https://huggingface.co/${MODEL_REPO}/resolve/${MODEL_REVISION}/${MODEL_FILE}" \
    && echo "${MODEL_SHA256}  /models/model.gguf" | sha256sum -c -

FROM docker.io/library/ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
# curl is for the container's own health check; llama-server needs libcurl and libgomp.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libcurl4 ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* && useradd --create-home --uid 1001 lm
COPY --from=fetch /opt/llama /opt/llama
COPY --from=fetch /llama.sha256 /opt/llama/SHA256
COPY --from=fetch /models/model.gguf /models/model.gguf
ARG MODEL_NAME
ENV MODEL_NAME=${MODEL_NAME} LD_LIBRARY_PATH=/opt/llama
USER lm
EXPOSE 8080
# One request at a time, a bounded context, CPU only. No web UI, no model downloads.
CMD ["/opt/llama/llama-server", "--model", "/models/model.gguf", "--host", "0.0.0.0", \
     "--port", "8080", "--ctx-size", "6144", "--parallel", "1", "--threads", "6", \
     "--no-webui", "--jinja"]
