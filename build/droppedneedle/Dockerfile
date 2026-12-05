ARG UPSTREAM_IMAGE
FROM rust:1.100.0-bookworm AS build
RUN apt-get update && apt-get install -y --no-install-recommends \
      cmake clang pkg-config git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
ARG UPSTREAM_COMMIT
WORKDIR /src
RUN git init && git remote add origin https://github.com/DroppedNeedle/DroppedNeedle.git \
    && git fetch --depth 1 origin "${UPSTREAM_COMMIT}" \
    && git checkout --detach FETCH_HEAD
ARG PATCH
COPY ${PATCH} /tmp/labels.patch
RUN git apply --check /tmp/labels.patch && git apply /tmp/labels.patch
COPY droppedneedle-3.3.0-wav-naming.patch /tmp/wav-naming.patch
RUN git apply --check /tmp/wav-naming.patch && git apply /tmp/wav-naming.patch
RUN cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-compat record_label --lib \
    && cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-library wav_naming_uses_matched_metadata_without_writing_tags --lib \
    && cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-catalog version::tests --lib \
    && cargo build --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --bin droppedneedle

FROM ${UPSTREAM_IMAGE}
ARG COMMIT_TAG
ARG VCS_REF
ENV COMMIT_TAG=${COMMIT_TAG}
COPY --from=build --chmod=0755 /src/server/target/local/droppedneedle /usr/local/bin/droppedneedle
COPY *.patch release.json README.md LICENSE-AGPLv3.txt /usr/share/doc/droppedneedle/needle-labels/
LABEL org.opencontainers.image.source="https://github.com/brahimvandenbrande/umbrel-community-app-store" \
      org.opencontainers.image.version="${COMMIT_TAG}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.licenses="AGPL-3.0-or-later"
