"""Atendimento do grupo. Execute com Python 3.10 ou superior."""

import argparse
import json
import os
import re
import sqlite3
import time
from getpass import getpass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen


FORMATO = 'Nome;CPF ou CNPJ;"descreva o que aconteceu"'
ENTRADA = "http://127.0.0.1:8091/chamados"
ESTADO = Path(__file__).with_name(".atendimento.sqlite3")


def interpretar(texto):
    campos = re.fullmatch(r'([^;\r\n]+);([^;\r\n]+);"((?:[^"]|"")*)"', texto.strip())
    if not campos:
        raise ValueError('Separe os três campos com ponto e vírgula e coloque a demanda entre aspas.')
    nome, documento, demanda = (valor.strip() for valor in campos.groups())
    if not re.fullmatch(r'(?:[0-9]{11}|[0-9]{14}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|[0-9]{2}\.[0-9]{3}\.[0-9]{3}/[0-9]{4}-[0-9]{2})', documento):
        raise ValueError("Confira o documento. Use um CPF de 11 ou um CNPJ de 14 dígitos.")
    if not nome or not demanda:
        raise ValueError("Preencha o nome e conte o que aconteceu.")
    if len(nome) + len(demanda) > 1900:
        raise ValueError("Resuma seu chamado em até 1900 caracteres, contando o nome.")
    return dict(nome=nome, documento=re.sub(r'\D', '', documento), demanda=demanda.replace('""', '"'))


def post(url, dados, timeout=55):
    corpo = json.dumps(dados).encode()
    pedido = Request(url, corpo, {"Content-Type": "application/json"})
    with urlopen(pedido, timeout=timeout) as resposta:
        return resposta.read()


def telegram(token, metodo, dados):
    resposta = json.loads(post(f"https://api.telegram.org/bot{token}/{metodo}", dados))
    if not resposta.get("ok"):
        raise RuntimeError("O Telegram recusou a solicitação.")
    return resposta["result"]


def destino(token, chat):
    class Notificacao(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/notificar":
                self.send_error(404)
                return
            try:
                tamanho = int(self.headers.get("Content-Length", 0))
                if not 0 < tamanho <= 32768:
                    raise ValueError
                dados = json.loads(self.rfile.read(tamanho))
                chave, texto = dados["protocolo"], dados["texto"]
                if not isinstance(chave, str) or not chave.isdigit() or not isinstance(texto, str) or not texto:
                    raise ValueError
            except (ValueError, TypeError, KeyError):
                self.send_error(400)
                return
            try:
                with sqlite3.connect(ESTADO) as db:
                    if not db.execute("select 1 from enviados where id = ?", (chave,)).fetchone():
                        telegram(token, "sendMessage", {"chat_id": chat, "text": texto})
                        db.execute("insert into enviados values (?)", (chave,))
            except (OSError, RuntimeError, sqlite3.Error):
                self.send_error(502)
                return
            self.send_response(200)
            self.end_headers()

    return HTTPServer(("127.0.0.1", 8092), Notificacao)


def acompanhar(token, chat):
    with sqlite3.connect(ESTADO) as db:
        db.execute("create table if not exists enviados (id text primary key)")
        db.execute("create table if not exists leitura (id integer primary key, proximo integer)")
        db.execute("insert or ignore into leitura values (1, 0)")
        db.commit()
        servidor = destino(token, chat)
        Thread(target=servidor.serve_forever, daemon=True).start()
        print("Bot pronto. Aguardando um chamado no Telegram.", flush=True)
        while True:
            offset = db.execute("select proximo from leitura where id = 1").fetchone()[0]
            try:
                atualizacoes = telegram(token, "getUpdates", dict(offset=offset, timeout=25, allowed_updates=["message"]))
                for item in atualizacoes:
                    numero = item["update_id"]
                    mensagem = item.get("message", {})
                    if "text" in mensagem:
                        origem = mensagem["chat"]["id"]
                        try:
                            dados = interpretar(mensagem["text"])
                        except ValueError as erro:
                            telegram(token, "sendMessage", dict(chat_id=origem, text=f"Para abrir um chamado, use {FORMATO}\n{erro}"))
                        else:
                            post(ENTRADA, dict(protocolo=str(numero), **dados))
                            print(f"Chamado {numero} entregue.", flush=True)
                    db.execute("update leitura set proximo = ? where id = 1", (numero + 1,))
                    db.commit()
            except (OSError, RuntimeError) as erro:
                codigo = erro.code if isinstance(erro, HTTPError) else type(erro).__name__
                print(f"Falha de comunicação ({codigo}). Nova tentativa em 5 segundos.", flush=True)
                time.sleep(5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--descobrir-chat", action="store_true")
    args = parser.parse_args()
    token = os.getenv("TELEGRAM_BOT_TOKEN") or getpass("Token do BotFather (oculto): ").strip()
    if args.descobrir_chat:
        for item in telegram(token, "getUpdates", {"timeout": 0}):
            conversa = item.get("message", {}).get("chat", {})
            if conversa:
                print(conversa["id"], conversa.get("first_name") or conversa.get("title"))
    else:
        acompanhar(token, os.getenv("TELEGRAM_CHAT_ID") or input("Chat ID do integrante: ").strip())
