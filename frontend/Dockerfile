FROM node:26-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Runs as a normal user, so it listens on 8080
FROM nginxinc/nginx-unprivileged:stable-alpine
COPY password.sh /docker-entrypoint.d/
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
