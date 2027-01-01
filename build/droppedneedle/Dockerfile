ARG UPSTREAM_IMAGE
FROM ${UPSTREAM_IMAGE}
ARG COMMIT_TAG
ARG VCS_REF
ENV COMMIT_TAG=${COMMIT_TAG}
COPY --chmod=0755 droppedneedle /usr/local/bin/droppedneedle
COPY static /app/static
COPY NOTICES-web-ui.txt /usr/share/doc/droppedneedle/NOTICES-web-ui.txt
COPY openapi.json openapi.d.ts *.patch release.json README.md LICENSE-AGPLv3.txt /usr/share/doc/droppedneedle/needle-labels/
LABEL org.opencontainers.image.source="https://github.com/brahimvandenbrande/umbrel-community-app-store" \
      org.opencontainers.image.version="${COMMIT_TAG}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.licenses="AGPL-3.0-or-later"
