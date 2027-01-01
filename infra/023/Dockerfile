# Use infra/023 as the build context. Pin a reviewed image digest for release.
FROM node:24-bookworm-slim
WORKDIR /srv
COPY server.mjs limits.mjs ./
USER node
ENV NODE_ENV=production MBD_MODE=off
CMD ["node","server.mjs"]
