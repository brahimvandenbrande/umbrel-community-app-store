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
COPY droppedneedle-3.5.0-wav-naming.patch /tmp/wav-naming.patch
RUN git apply --check /tmp/wav-naming.patch && git apply /tmp/wav-naming.patch
COPY droppedneedle-3.5.0-label-aliases.patch /tmp/label-aliases.patch
RUN git apply --check /tmp/label-aliases.patch && git apply /tmp/label-aliases.patch
RUN cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-kernel record_label_aliases --lib \
    && cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-compat record_label --lib \
    && cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-library wav_naming_uses_matched_metadata_without_writing_tags --lib \
    && cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-catalog version::tests --lib \
    && cargo build --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --bin droppedneedle \
    && install -m 0755 /src/server/target/local/droppedneedle /src/droppedneedle-production \
    && /src/droppedneedle-production --print-openapi > /src/openapi.json

# Cache the shared integration dependencies before patch regression checks.
FROM build AS aliases-verified
COPY droppedneedle-3.5.0-label-module.patch /tmp/label-module.patch
RUN git apply --check /tmp/label-module.patch && git apply /tmp/label-module.patch \
    && cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-compat record_label --lib
COPY droppedneedle-3.5.0-label-alias-tests.patch /tmp/label-alias-tests.patch
RUN git apply --check /tmp/label-alias-tests.patch && git apply /tmp/label-alias-tests.patch \
    && cargo test --profile local --config 'profile.local.package.droppedneedle.opt-level=0' --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --test compat record_label_aliases_are_shared_live_and_reversible

# Normalize genre browsing without rewriting indexed tags or music files.
FROM aliases-verified AS tested
COPY droppedneedle-3.5.0-genres.patch /tmp/genres.patch
RUN git apply --check /tmp/genres.patch && git apply /tmp/genres.patch \
    && git apply --reverse --exclude=server/tests/compat/compat_library_journeys.rs /tmp/genres.patch \
    && if cargo test --profile local --config 'profile.local.package.droppedneedle.opt-level=0' --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --test compat genre_browsing_is_canonical_counted_and_filterable_without_retagging > /tmp/genre-before.log 2>&1; then \
        cat /tmp/genre-before.log; exit 1; \
       else \
        cat /tmp/genre-before.log; \
        grep -F 'genre_browsing_is_canonical_counted_and_filterable_without_retagging ... FAILED' /tmp/genre-before.log; \
       fi \
    && git apply --exclude=server/tests/compat/compat_library_journeys.rs /tmp/genres.patch \
    && rustfmt --edition 2024 --config skip_children=true \
      server/catalog/src/local/mod.rs server/catalog/src/local/genres.rs \
      server/catalog/src/local/player.rs server/catalog/src/local/sql.rs \
      server/catalog/src/local/sqlite.rs server/catalog/src/local/store.rs \
      server/catalog/src/local/stores.rs server/catalog/src/local/view/reads.rs \
      server/catalog/src/local/view/tallies/sql.rs server/library/src/management/genre.rs \
      server/tests/compat/compat_library_journeys.rs \
    && cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-library management::genre --lib \
    && cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-catalog genre_browsing --lib \
    && cargo test --profile local --config 'profile.local.package.droppedneedle.opt-level=0' --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --test compat genre_browsing_is_canonical_counted_and_filterable_without_retagging

# Official stays primary; outages may use the pinned BrainzMash executor.
FROM tested AS fallback
COPY droppedneedle-3.5.0-musicbrainz-fallback-tests.patch /tmp/fallback-tests.patch
RUN git apply --check /tmp/fallback-tests.patch && git apply /tmp/fallback-tests.patch \
    && if cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-providers official_fallback --lib > /tmp/fallback-before.log 2>&1; then \
        cat /tmp/fallback-before.log; exit 1; \
       else \
        cat /tmp/fallback-before.log; \
        grep -F 'official_fallback_preserves_identity_and_request_policy ... FAILED' /tmp/fallback-before.log; \
       fi
COPY droppedneedle-3.5.0-musicbrainz-fallback.patch /tmp/fallback.patch
RUN git apply --check /tmp/fallback.patch && git apply /tmp/fallback.patch \
    && cargo test --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle-providers --lib \
    && cargo test --manifest-path server/Cargo.toml -p droppedneedle-gates \
    && bash server/scripts/library-file-gate.sh \
    && cargo test --profile local --config 'profile.local.package.droppedneedle.opt-level=0' --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --test server providers_musicbrainz

# Legacy indexed tags remain visible when a track has no child genre rows.
FROM fallback AS legacy-genres
COPY droppedneedle-3.5.0-legacy-genre-tests.patch /tmp/legacy-genre-tests.patch
RUN git apply --check /tmp/legacy-genre-tests.patch && git apply /tmp/legacy-genre-tests.patch \
    && if cargo test --profile local --config 'profile.local.package.droppedneedle.opt-level=0' --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --test compat genre_browsing_is_canonical_counted_and_filterable_without_retagging > /tmp/legacy-before.log 2>&1; then \
        cat /tmp/legacy-before.log; exit 1; \
       else \
        cat /tmp/legacy-before.log; \
        grep -F 'genre_browsing_is_canonical_counted_and_filterable_without_retagging ... FAILED' /tmp/legacy-before.log && \
        grep -F 'legacy genre metadata survives missing child rows' /tmp/legacy-before.log; \
       fi
COPY droppedneedle-3.5.0-legacy-genre.patch /tmp/legacy-genre.patch
RUN git apply --check /tmp/legacy-genre.patch && git apply /tmp/legacy-genre.patch \
    && cargo test --profile local --config 'profile.local.package.droppedneedle.opt-level=0' --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --test compat genre_browsing_is_canonical_counted_and_filterable_without_retagging \
    && cargo test --profile local --config 'profile.local.package.droppedneedle.opt-level=0' --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --test compat record_label_aliases_are_shared_live_and_reversible \
    && cargo build --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --bin droppedneedle \
    && install -m 0755 /src/server/target/local/droppedneedle /src/droppedneedle-production \
    && /src/droppedneedle-production --print-openapi > /src/openapi.json

# Grouping locks preserve placement while proven explicit artist credits refresh.
FROM legacy-genres AS artist-credits
COPY droppedneedle-3.5.0-artist-credits-tests.patch /tmp/artist-credits-tests.patch
RUN git apply --check /tmp/artist-credits-tests.patch && git apply /tmp/artist-credits-tests.patch \
    && if cargo test --profile local --config 'profile.local.package.droppedneedle.opt-level=0' --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --test library rescan_files_recovers_slashed_id3v23_artists_and_links_them > /tmp/artist-credits-before.log 2>&1; then \
        cat /tmp/artist-credits-before.log; exit 1; \
       else \
        cat /tmp/artist-credits-before.log; \
        grep -F 'rescan_files_recovers_slashed_id3v23_artists_and_links_them ... FAILED' /tmp/artist-credits-before.log; \
       fi
COPY droppedneedle-3.5.0-artist-credits.patch /tmp/artist-credits.patch
RUN git apply --check /tmp/artist-credits.patch && git apply /tmp/artist-credits.patch \
    && cargo test --profile local --config 'profile.local.package.droppedneedle.opt-level=0' --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --test library rescan_files_recovers_slashed_id3v23_artists_and_links_them \
    && cargo test --manifest-path server/Cargo.toml -p droppedneedle-gates \
    && server/scripts/library-file-gate.sh \
    && cargo build --profile local --locked --manifest-path server/Cargo.toml \
      -p droppedneedle --bin droppedneedle \
    && install -m 0755 /src/server/target/local/droppedneedle /src/droppedneedle-production \
    && /src/droppedneedle-production --print-openapi > /src/openapi.json

FROM node:26.14.0-bookworm-slim AS frontend
WORKDIR /app/frontend
COPY --from=legacy-genres /src/frontend/package.json /src/frontend/pnpm-lock.yaml /src/frontend/pnpm-workspace.yaml /src/frontend/.npmrc ./
RUN npm install -g --no-audit --no-fund "$(node -p "require('./package.json').packageManager")" \
    && pnpm install --frozen-lockfile
COPY --from=legacy-genres /src/frontend/ ./
COPY --from=legacy-genres /src/openapi.json /app/openapi.json
ENV DROPPEDNEEDLE_BASE_PATH_PLACEHOLDER=1
RUN pnpm exec openapi-typescript /app/openapi.json -o src/lib/api/v3/openapi.d.ts \
    && pnpm check \
    && pnpm run build --sourcemap hidden \
    && node scripts/notices.mjs build /app/NOTICES-web-ui.txt

FROM ${UPSTREAM_IMAGE}
ARG COMMIT_TAG
ARG VCS_REF
ENV COMMIT_TAG=${COMMIT_TAG}
COPY --from=artist-credits --chmod=0755 /src/droppedneedle-production /usr/local/bin/droppedneedle
COPY --from=frontend /app/frontend/build /app/static
COPY --from=frontend /app/NOTICES-web-ui.txt /usr/share/doc/droppedneedle/NOTICES-web-ui.txt
COPY --from=artist-credits /src/openapi.json /usr/share/doc/droppedneedle/needle-labels/openapi.json
COPY --from=frontend /app/frontend/src/lib/api/v3/openapi.d.ts /usr/share/doc/droppedneedle/needle-labels/openapi.d.ts
COPY *.patch release.json README.md LICENSE-AGPLv3.txt /usr/share/doc/droppedneedle/needle-labels/
LABEL org.opencontainers.image.source="https://github.com/brahimvandenbrande/umbrel-community-app-store" \
      org.opencontainers.image.version="${COMMIT_TAG}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.licenses="AGPL-3.0-or-later"
