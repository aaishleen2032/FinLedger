FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG VITE_API_URL=/api
RUN npm run build && cp node_modules/@fontsource-variable/inter/LICENSE dist/inter-license.txt

FROM nginx:alpine
COPY nginx/http.conf /etc/nginx/conf.d/default.conf
COPY nginx/app.conf /etc/nginx/finledger.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80 443
HEALTHCHECK --interval=10s --timeout=4s --retries=6 CMD nginx -t && test -s /usr/share/nginx/html/index.html || exit 1
