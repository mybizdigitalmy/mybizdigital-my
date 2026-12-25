# Use only an isolated context with the six files below.
FROM node:24-bookworm-slim
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --ignore-scripts --no-fund --no-audit
COPY newsletter.mjs newsletter-guards.mjs staging-newsletter.mjs website-020f.mjs ./
USER node
CMD ["node","website-020f.mjs"]
