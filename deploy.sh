#!/bin/bash
# Deploy script para Oracle Cloud / VPS
# Uso: ./deploy.sh

set -e

echo "🚀 DocMind IA - Deploy Produção"

# Verifica .env
if [ ! -f .env ]; then
    echo "❌ .env não encontrado. Copie .env.example e preencha:"
    echo "   cp .env.example .env"
    echo "   # Edite SECRET_KEY e VITE_API_URL"
    exit 1
fi

# Verifica SECRET_KEY
if grep -q "sua-chave-secreta" .env; then
    echo "⚠️  SECRET_KEY ainda é o valor padrão!"
    echo "   Gere uma nova: openssl rand -hex 32"
    read -p "Continuar mesmo assim? (y/N) " -n 1 -r
    echo
    [[ ! $REPLY =~ ^[Yy]$ ]] && exit 1
fi

# Build e deploy
echo "📦 Building images..."
docker compose -f docker-compose.prod.yml build --no-cache

echo "🚀 Starting services..."
docker compose -f docker-compose.prod.yml up -d

echo "⏳ Waiting for health checks..."
sleep 10

# Verifica se subiu
if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ Backend saudável"
else
    echo "⚠️  Backend pode não estar pronto ainda"
fi

if curl -sf http://localhost/ > /dev/null 2>&1; then
    echo "✅ Frontend saudável"
else
    echo "⚠️  Frontend pode não estar pronto ainda"
fi

echo ""
echo "🎉 Deploy concluído!"
echo "   Frontend: http://$(curl -s ifconfig.me 2>/dev/null || echo 'SEU_IP')"
echo "   Backend API: http://$(curl -s ifconfig.me 2>/dev/null || echo 'SEU_IP'):8000"
echo "   Docs: http://$(curl -s ifconfig.me 2>/dev/null || echo 'SEU_IP'):8000/docs"
echo ""
echo "📋 Logs: docker compose -f docker-compose.prod.yml logs -f"
echo "🛑 Parar: docker compose -f docker-compose.prod.yml down"