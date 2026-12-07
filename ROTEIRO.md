# Demonstração em cinco vozes

Reservem cerca de cinco minutos. Antes de gravar, deixem o NiFi aberto no grupo do atendimento, o bot rodando e as conversas do cliente e do integrante prontas. Usem os exemplos do README. Cada pessoa pode explicar a sua parte como explicaria a um colega que faltou à aula.

| Quem | O que mostrar | Pergunta que guia a fala |
| --- | --- | --- |
| 1 · Cliente | Apresente o problema do boleto. Envie a mensagem da Lia e mantenha a conversa visível até aparecer no terminal o protocolo correspondente. | O que o cliente precisou informar para abrir o chamado? |
| 2 · Leitura em Python | Abra `interpretar` e a chamada a `post(ENTRADA, ...)`. Aponte o ponto e vírgula dentro da demanda da Lia. Mostre o protocolo no terminal. | Como o script preserva o texto e sabe qual mensagem já leu? |
| 3 · Fluxo no NiFi | No canvas, siga o caminho desde **Receber chamado**. Abra o roteador, mostre a regra de 11 dígitos e identifique onde o texto da Lia ganhou o prefixo de PF. | Quem decide para onde vai o pedido? |
| 4 · Entrega | Mostre a notificação da Lia na conversa do atendente. Envie a mensagem da Oficina Ipê na conversa do cliente e mostre a segunda notificação chegando. Leia os dois prefixos e a demanda da oficina. | O que mudou quando quem pediu ajuda foi uma empresa? |
| 5 · Auditoria | Abra o Data Provenance. Mostre um evento de cada ramo, confira os atributos e acompanhe uma linhagem. Encerre mostrando a posição de **InvokeHTTP** e **HandleHttpResponse** no fluxo. | Como provar que aquele aviso veio do pedido que acabamos de enviar? |

Se sobrar meio minuto, envie `Lia;123;"Quero uma segunda via"`. Mostre a orientação que volta ao cliente e explique em que ponto o documento curto foi recusado.

Na entrega, incluam o link da gravação e confiram se o professor consegue abrir tanto o vídeo quanto o repositório. O trecho que comprova o resultado é a chegada dos dois avisos no Telegram durante a apresentação.
