[English](../mentoring.md) | **Português**

# Guia de mentoria: lakehouse de vendas de bebidas

Leia o README e brinque com o simulador primeiro. Responda por conta própria, por escrito. Depois compare com a lista abaixo de cada pergunta e com os registros de decisão.

## Engenharia sênior

**1. A fonte muda o nome de `amount` para `gross_amount`. Siga o arquivo, etapa por etapa.**

- O cabeçalho é comparado com o contrato antes de qualquer gravação, então a carga para com `SourceError`.
- Os leitores continuam com a última versão publicada.
- O mesmo nome com outro significado passaria em todas as verificações. Nenhum teste acha isso; só um acordo com a fonte.

**2. O job morre depois de gravar `fct_sales`. O que cada leitor vê, e o que você conserta?**

- Quem lê a versão publicada vê a versão antiga. Quem lê a pasta vê um fato novo e um resumo velho.
- Nada é consertado à mão. A carga roda de novo.
- Uma resposta forte pergunta como sabemos disso, e aponta o teste que falha em cada uma das 13 gravações.

**3. Por que "recebidas menos válidas menos recusadas" é um jeito ruim de contar duplicatas?**

- A equação é verdadeira por construção, então nunca consegue avisar.
- Uma contagem só é evidência quando é feita em outro lugar, por outro código.

**4. Duas linhas do mesmo arquivo têm a mesma venda e valores diferentes. E agora?**

- Nenhuma pode ser escolhida por sorte. As duas esperam na quarentena, com um motivo.
- Uma cópia exata é outro caso: uma fica, e a outra diz qual linha ficou.

## Principal engineer

**5. Quando a reconstrução completa deixa de ser a escolha certa? Dê um número e diga como mede.**

- Uma fração da janela de tempo, não um número de linhas. A medição é `make measure`.
- O que vem depois: juntar só os lotes alterados. Quanto custa: caminhos separados para atrasos, correções e lotes recusados.
- Por que Spark não é o próximo passo.

**6. Alguém roda VACUUM na sexta, depois de uma carga recusada. O que acontece na segunda?**

- O VACUUM protege a versão mais nova. Depois de uma carga recusada, não é essa que os leitores usam.
- Passado o tempo de espera, os arquivos da versão publicada somem, e o relatório falha.
- `clean()` protege as versões para as quais as publicações apontam. Uma resposta melhor também pergunta quem tem permissão para rodar VACUUM.

**7. Dois agendadores iniciam a mesma carga. Que garantia você tem, e quem a dá?**

- Os dois podem gravar. Só um pode publicar, porque ambos trocam o mesmo ponteiro e o Delta recusa o segundo.
- A garantia vem do armazenamento, e não de uma verificação em Python, que deixaria uma brecha.
- No Amazon S3 real isso depende da configuração, e o emulador não prova nada a respeito.

**8. O limite de 2% nunca foi ultrapassado, e o norte está errado há um mês. Como isso aconteceu?**

- A fração foi medida sobre linhas demais: o lote inteiro ou, pior, todo o histórico.
- Um segundo limite por grupo, com tamanho mínimo, para que grupos pequenos não deem alarmes falsos.
- O que ainda passa: uma região que não envia nada. Para isso é preciso uma lista do que deveria chegar.

## Principal architect

**9. A diretoria de vendas pergunta por que o número de abril mudou. O que a arquitetura precisa saber responder?**

- Qual versão publicada disse o quê, qual lote mudou o número, e em quanto. As versões podem ser comparadas.
- Quem avisa os leitores, e antes de qual reunião. É dever de uma pessoa, não de uma tabela.

**10. Outro time quer ler `gold/fct_sales` direto, com a ferramenta dele. Você permite?**

- Ler a pasta pula a auditoria, e permissões não distinguem uma versão publicada de outra.
- As opções: uma view ou cópia publicada para eles, um catálogo compartilhado, ou um aceite de risco por escrito.
- O custo de cada opção para aquele time, e o sinal de que um catálogo compensa.

**11. Quem é dono da quarentena?**

- O time que consegue consertar a fonte, com prazo e com um número que alguém acompanha.
- Quarentena sem dono é um jeito lento de perder dados.

**12. Você precisa defender o DuckDB diante de um time que só conhece Spark. O que diz, e o que admite?**

- Um processo, três pacotes, o mesmo total até o centavo, e segundos no lugar de um cluster.
- A memória de um computador é um limite rígido. O formato das tabelas é aberto, então o motor pode mudar depois.
- O conhecimento do time faz parte do custo. Recusar a mudança pode ser a decisão certa.

## Como ler uma resposta

| Nível | Procure |
|---|---|
| Engenharia sênior | Uma solução correta, seus testes e como ela falha |
| Principal engineer | A opção recusada, o que quebra com dez vezes o volume, e o custo |
| Principal architect | Quem é dono da decisão, quando revê-la, e o que ela impõe a outros times |

## A mesma ideia em outros repositórios

Leia as duas decisões lado a lado. A ideia é a mesma, e os motivos não.

| Ideia | Aqui | Lá |
|---|---|---|
| Os leitores mudam com uma só gravação | [0005](adr/0005-write-audit-publish.md) | [Referências Azure: um log de tabela com gravação condicional](https://github.com/sophie-pyxis/azure-architecture-reference/blob/main/docs/pt-BR/adr/0003-table-log-with-conditional-write.md) |
| Cada linha tem um destino contado | [0007](adr/0007-three-destinations.md) | [Escalações de LoL: chaves com tipo e recusas contadas](https://github.com/sophie-pyxis/lol-win-prediction/blob/main/docs/pt-BR/adr/0004-typed-keys-and-counted-refusals.md) |
| Parar, ou seguir com uma marca | [0008](adr/0008-judge-batch-and-group.md) | [GRARED: recusar o impossível, avisar sobre o improvável](https://github.com/sophie-pyxis/IAG_USP-GRARED-v2/blob/main/docs/pt-BR/adr/0004-refuse-or-warn.md) |
| O que um emulador não prova | [0009](adr/0009-emulators-only.md) | [Escore de crédito: o notebook e a nuvem rodam as mesmas regras](https://github.com/sophie-pyxis/case-ml-scoring-api/blob/main/docs/pt-BR/adr/0005-rules-apart-from-adapters.md) |

**Compare.** Este caso para uma publicação por causa de um grupo ruim, e o GRARED avisa sobre um valor improvável e continua. O que há de diferente em quem lê cada resultado?

Que nível cada decisão teria na sua empresa, e quem aprovaria? O [guia de decisão](https://github.com/sophie-pyxis/adr_hub/blob/main/docs/pt-BR/decision-guide.md) do ADR Hub ajuda a responder.

O curso gratuito [Sopa Architecture Formation](https://sophie-pyxis.github.io/sopa-architecture-formation/pt/#casos) mostra as aulas que usam este repositório.
