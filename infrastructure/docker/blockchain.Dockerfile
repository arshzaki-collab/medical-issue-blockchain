FROM node:22-alpine

WORKDIR /app/blockchain
COPY blockchain/package*.json ./
RUN npm ci
COPY blockchain/ ./

RUN npx hardhat compile
EXPOSE 8545

CMD ["sh", "-c", "npx hardhat node --hostname 0.0.0.0 --port 8545 & sleep 4 && npx hardhat run scripts/deploy.ts --network localhost && wait"]
