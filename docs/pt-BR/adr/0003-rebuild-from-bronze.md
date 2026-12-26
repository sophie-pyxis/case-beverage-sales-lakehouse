[English](../../adr/0003-rebuild-from-bronze.md) | **Português**

# 0003: Reconstruir silver e gold a partir do bronze

**Status:** aceita; confirmada com medições na versão 2 | **Arquiteta:** Sophie Pyxis

## Contexto

Arquivos são reenviados e correções chegam atrasadas. Só acrescentar linhas contaria tudo em dobro.

## Decisão

O bronze troca apenas a partição do seu lote. Silver e gold são reconstruídos a partir de todo o bronze, e o lote mais novo vence em cada venda. O lote tem como nome a data completa, porque `2025-9-30` vem depois de `2025-10-01` na ordem de texto. Se uma carga recusada deixou linhas no bronze, a carga seguinte restaura antes a versão publicada.

## Opções recusadas

- Delta MERGE das linhas alteradas: mais barato em volume, mas cada linha atrasada, correção e lote recusado pede um caminho e testes próprios.
- Só acrescentar: simples, e errado no primeiro arquivo repetido.

## Consequências

- Repetir a carga dá as mesmas linhas em todas as tabelas; um teste compara todas.
- A ordem de chegada não importa.
- O custo cresce com o histórico: 2.010.000 linhas levaram menos de 10 segundos em um notebook (`docs/timings.json`).
- Todas as tabelas passam pela memória.

## O sinal de que é hora de mudar

A reconstrução completa usa mais da metade da janela de tempo, ou o histórico não cabe mais na memória. Meça com `make measure`.

## Fontes

- Helland, P. (2012). Idempotence is not a medical condition. *Communications of the ACM*, 55(5). [Link](https://doi.org/10.1145/2160718.2160734)
- Armbrust, M. et al. (2020). Delta Lake: high-performance ACID table storage over cloud object stores. *Proceedings of the VLDB Endowment*, 13(12). [Link](https://doi.org/10.14778/3415478.3415560)
