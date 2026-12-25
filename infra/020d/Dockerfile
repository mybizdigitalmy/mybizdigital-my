FROM node:24-bookworm-slim
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --ignore-scripts --no-fund --no-audit
COPY preview.mjs preview-config.mjs newsletter-guards.mjs ./
USER node
CMD ["node","preview.mjs"]
