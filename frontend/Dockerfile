FROM node:20-slim

WORKDIR /app

# Copy dependency configs
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy application source
COPY . .

EXPOSE 5173

# Start Vite dev server exposing to host network
CMD ["npm", "run", "dev", "--", "--host"]
