# Relatório – Trabalho de Processamento de Voz

## 1. Informações gerais

- Dicliplina: Processamento de Voz
- Semestre: 2026.1
- Professora/Professor: Fernando Gil
- Alunos: Raphaela Barbosa, Pedro Cintra e Enzo Sampaio
- Data: 15/10/2026

## 4. Objetivo do trabalho

Texto

## Desenvolvimento - Parte 1

### Comandos usados para setar o docker

Instalação compativel com LXC - Instalação com versão mais recente apresentou problemas com o LXC

#### apt update
VER=5:28.5.2-1~ubuntu.24.04~noble
apt install -y docker-ce=$VER docker-ce-cli=$VER docker-buildx-plugin docker-compose-plugin \
  containerd.io=1.7.28-1~ubuntu.24.04~noble

apt-mark hold docker-ce docker-ce-cli containerd.io

#### Iniciar e testar
systemctl enable --now docker
systemctl is-active docker
docker run --rm hello-world

#### Subir
cd "/root/Clube do livro/Trab_ProcVoz_2026"
docker compose up -d --build
docker compose ps

### Down e Up
docker compose down -v
docker compose up -d --build

#### Log em caso de erro
docker compose logs db --tail 40

#### Nota:
Subir o resto agora após erro por demora para subir e docker acusou “unhealthy”.

docker compose ps
docker compose up -d
docker compose ps

O primeiro ps deve mostrar o db como healthy. Se ainda aparecer starting, espere uns 15 segundos e repita. O up -d cria api e web. No final, os três devem aparecer como running.

#### Acesso

http://100.96.24.62/login.html

