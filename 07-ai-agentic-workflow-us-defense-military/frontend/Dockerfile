# Build the static workbench, serve it with nginx on :5173
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm install --no-audit --no-fund
COPY . .
ARG VITE_API_URL=http://localhost:8000
ARG VITE_FRONTEND_API_KEY=dev-frontend-key
ARG VITE_MOCK=0
ENV VITE_API_URL=$VITE_API_URL VITE_FRONTEND_API_KEY=$VITE_FRONTEND_API_KEY VITE_MOCK=$VITE_MOCK
RUN npm run build

FROM nginx:1.27-alpine
RUN printf 'server {\n  listen 5173;\n  root /usr/share/nginx/html;\n  location / { try_files $uri /index.html; }\n}\n' > /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 5173
