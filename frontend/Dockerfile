# =============================================================================
# Frontend image — multi-stage:
#   dev  : Vite dev server with hot reload + API proxy (Compose default)
#   prod : static build served by nginx with /api + /ws reverse proxy
# =============================================================================
FROM node:20-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install

# --------------------------------------------------------------------- dev
FROM deps AS dev
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]

# -------------------------------------------------------------------- build
FROM deps AS build
COPY . .
RUN npm run build

# --------------------------------------------------------------------- prod
FROM nginx:1.27-alpine AS prod
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1
