# Atendimento pelo Telegram com Apache NiFi

Lia precisa da segunda via de um boleto. Já a Oficina Ipê quer saber por que uma nota ficou pendente. As duas podem escrever para o mesmo bot. Quem recebe o chamado já vê se está atendendo uma pessoa ou uma empresa e o que ela precisa resolver.

## Como rodar no Windows

1. Use o JDK 21, o Apache NiFi 2.11.0 e Python 3.10 ou superior. O script usa a biblioteca padrão do Python. Na pasta do NiFi, confira o caminho do JDK e inicie o serviço.

   ```powershell
   $env:JAVA_HOME = 'C:\Program Files\Java\jdk-21.0.12.1'
   .\bin\nifi.cmd start
   ```

2. Abra [a interface local do NiFi](https://localhost:8443/nifi). Na instalação padrão, o primeiro acesso usa as credenciais geradas em `logs/nifi-app.log`. Arraste **Process Group** para a tela, escolha a opção de importar um arquivo e selecione `atendimento.json`. Entre no grupo, abra **Controller Services** nas configurações e habilite **Contexto dos chamados**. Volte ao canvas e inicie o grupo.
3. Para ensaiar, abra o PowerShell na pasta deste repositório e execute `python ensaio.py`. Ele passa dois pedidos pelo NiFi e confere o texto recebido em um destinatário local. Também envia um documento curto e exige HTTP 400. Encerre o ensaio antes de ligar o bot, pois os dois usam a porta 8092.
4. Para a demonstração no Telegram, peça ao integrante que vai receber as notificações para abrir [o bot do grupo](https://t.me/carlos_cadastro_lab_bot) e enviar `/start`. Execute `python bot.py --descobrir-chat`, informe o token do BotFather no campo oculto e anote o ID da conversa desse integrante. Essa consulta lê mensagens pendentes. Se a lista vier vazia, envie uma nova mensagem com o leitor do bot parado.
5. Execute `python bot.py` e informe o token e o ID. Deixe apenas uma cópia do script em execução e use o bot em modo de polling, com webhook desativado. Envie os exemplos abaixo, um de cada vez. Com o cliente e o atendente em conversas diferentes, fica fácil mostrar quem abriu o chamado e quem recebeu o aviso.

## Duas mensagens para experimentar

Os documentos são exemplos fictícios. A regra da atividade conta os dígitos após remover a máscara. A demanda aceita ponto e vírgula e usa duas aspas seguidas para representar uma aspa dentro do texto.

```text
Lia;123.456.789-01;"Meu boleto venceu; posso pedir outro?"
Oficina Ipê;12.345.678/0001-90;"A nota aparece como ""pendente""."
```

Na conversa do integrante, a saída esperada é

```text
Abertura de chamado PF, dados do cliente: Lia | CPF 12345678901 | Meu boleto venceu; posso pedir outro?
Abertura de chamado PJ, dados da empresa: Oficina Ipê | CNPJ 12345678000190 | A nota aparece como "pendente".
```

## O caminho de um chamado

O Python consulta `getUpdates`, interpreta o texto e faz um POST JSON para `127.0.0.1:8091/chamados`. O `update_id` vira o protocolo. O script guarda em SQLite a posição de leitura para continuar de onde parou quando for reiniciado.

No NiFi, **HandleHttpRequest** recebe o pedido. **EvaluateJsonPath** extrai nome, documento, demanda e protocolo para atributos do FlowFile. **RouteOnAttribute** verifica os campos e escolhe PF para 11 dígitos ou PJ para 14. Cada ramo usa **ReplaceText** para montar o texto que o integrante vai ler.

**InvokeHTTP** envia esse texto a `127.0.0.1:8092/notificar`. Esse pequeno serviço em `bot.py` chama `sendMessage` por HTTPS e mantém o token fora do fluxo e do histórico do NiFi. O **StandardHttpContextMap** permite que **HandleHttpResponse** responda à conexão aberta pelo Python. O código 200 confirma a entrega, 400 indica entrada inválida e 502 indica falha no envio.

Se o destino ficar indisponível, o leitor espera cinco segundos e tenta de novo. O notificador guarda os protocolos já entregues para evitar reenvios comuns. Se o processo cair no instante entre a confirmação do Telegram e a gravação local, pode ocorrer duplicidade. As filas do NiFi têm limites de 100 itens ou 10 MB para controlar o acúmulo entre etapas.

## Como acompanhar pelo Data Provenance

Envie um exemplo, anote o protocolo impresso no terminal e abra **Data Provenance** no menu do NiFi. Filtre pelo horário e pelo componente **Montar chamado PF** ou **Montar chamado PJ**. Abra um evento e confira **Attributes** e **Content**. Em **Show lineage**, acompanhe o mesmo FlowFile desde a entrada até a resposta. Repita com o segundo cliente para ver o outro ramo.

O FlowFile Repository guarda o estado e os atributos necessários para recuperar as filas. O Content Repository guarda os bytes do chamado. O Provenance Repository registra os eventos que permitem reconstruir o caminho na apresentação. Usem dados fictícios durante a gravação, porque nome, documento e demanda aparecem nessa trilha.

O [roteiro da demonstração](ROTEIRO.md) divide a gravação entre os cinco integrantes. Referências técnicas: [processadores HTTP do Apache NiFi](https://nifi.apache.org/components/org.apache.nifi.processors.standard.HandleHttpRequest/) e [API de bots do Telegram](https://core.telegram.org/bots/api).
