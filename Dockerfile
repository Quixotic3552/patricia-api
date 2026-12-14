FROM debian:bookworm-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends \
    git make g++ clang ca-certificates && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 https://github.com/Adam-Kulju/Patricia /src
WORKDIR /src/engine
# avoid building for the build machine's exact CPU, which can crash on the host
RUN sed -i 's/-march=native//g' Makefile && make -B

FROM python:3.12-slim
WORKDIR /app
COPY --from=build /src/engine/patricia /app/patricia
COPY patricia_server.py /app/patricia_server.py
ENV PORT=7860
EXPOSE 7860
CMD ["python", "patricia_server.py", "/app/patricia"]
