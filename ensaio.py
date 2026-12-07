"""Ensaio com o NiFi real e um destinatário local no lugar do Telegram."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from urllib.error import HTTPError

from bot import ENTRADA, interpretar, post


def main():
    recebidos = []

    class CaixaDeTeste(BaseHTTPRequestHandler):
        def do_POST(self):
            tamanho = int(self.headers["Content-Length"])
            recebidos.append(json.loads(self.rfile.read(tamanho)))
            self.send_response(200)
            self.end_headers()

    with HTTPServer(("127.0.0.1", 8092), CaixaDeTeste) as caixa:
        Thread(target=caixa.serve_forever, daemon=True).start()
        casos = [
            ('Lia;123.456.789-01;"Meu boleto venceu; posso pedir outro?"',
             "Abertura de chamado PF, dados do cliente: Lia | CPF 12345678901 | Meu boleto venceu; posso pedir outro?"),
            ('Oficina Ipê;12.345.678/0001-90;"A nota aparece como ""pendente""."',
             'Abertura de chamado PJ, dados da empresa: Oficina Ipê | CNPJ 12345678000190 | A nota aparece como "pendente".'),
        ]
        for numero, (entrada, esperado) in enumerate(casos, start=1):
            post(ENTRADA, dict(protocolo=str(numero), **interpretar(entrada)))
            assert recebidos[-1] == {"protocolo": str(numero), "texto": esperado}, recebidos
            print(esperado)
        try:
            post(ENTRADA, dict(protocolo="3", nome="Lia", documento="123", demanda="Teste"))
        except HTTPError as erro:
            assert erro.code == 400, erro.code
        else:
            raise AssertionError("O NiFi aceitou o documento incompleto.")
        assert len(recebidos) == 2
        caixa.shutdown()
    print("PF e PJ entregues. Documento incompleto recusado com HTTP 400.")


if __name__ == "__main__":
    main()
