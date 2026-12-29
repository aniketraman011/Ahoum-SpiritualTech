FROM nginx:1.27-alpine

RUN rm -f /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/ahoum.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
