# PipelineIQ Frontend — React + Vite, served as static files via nginx
#
# Multi-stage build: 'builder' compiles the TypeScript/React app into
# static HTML/CSS/JS, then the final stage is just nginx serving those
# files — no Node.js runtime needed in production, which keeps the
# image small and avoids running a dev server in production.

FROM node:22-slim AS builder

WORKDIR /build

COPY package.json package-lock.json* ./
RUN npm install

COPY . .
RUN npm run build


FROM nginx:1.27-alpine AS runtime

COPY --from=builder /build/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost:80 || exit 1

CMD ["nginx", "-g", "daemon off;"]
