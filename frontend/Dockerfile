FROM node:18-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci

# Copy source code
COPY . .

# Build for production
RUN npm run build

# Expose Vite preview port
EXPOSE 5173

# Serve the built app
CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0"]
