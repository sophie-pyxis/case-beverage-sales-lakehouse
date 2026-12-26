[English](../../adr/0008-judge-batch-and-group.md) | **Português**

# 0008: Julgar o lote e cada grupo

**Status:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

A versão 1 dividia todas as linhas recusadas por todas as linhas já carregadas. Um lote com dez linhas quebradas em dez passava, porque havia mil linhas boas no histórico. Uma região podia estar toda quebrada e continuar abaixo do limite total.

## Decisão

O limite de 2% vale só para o lote novo. Um segundo limite, de 10%, vale para cada região desse lote. Grupos com menos de 50 linhas não são julgados. Coluna, limites e tamanho mínimo ficam no contrato.

## Opções recusadas

- Um limite para tudo: a média esconde o grupo pequeno.
- O mesmo limite para todo grupo: grupos pequenos dariam alarmes falsos.
- Um teste estatístico por grupo: melhor quando há histórico, e mais difícil de explicar às três da manhã.

## Consequências

- No estudo, 80 de 5.050 linhas (1,6%) passam no primeiro limite, e 80 de 603 linhas do norte (13,3%) falham no segundo.
- A mensagem diz o nome do grupo, então a operação sabe a quem ligar.
- Os números 10% e 50 são escolhas para estes dados sintéticos, não um padrão.

## O sinal de que é hora de mudar

O segundo limite dá alarmes falsos, ou um grupo quebrado com menos de 50 linhas passa. Então defina os limites pelo histórico de cada grupo.

## Fontes

- Race Disparity Unit, Cabinet Office (2020). *Ethnicity data: how similar or different are aggregated ethnic groups?* [Link](https://www.gov.uk/government/publications/ethnicity-data-how-similar-or-different-are-aggregated-ethnic-groups/ethnicity-data-how-similar-or-different-are-aggregated-ethnic-groups)
- Cochran, W. G. (1977). *Sampling techniques*, 3rd ed. Wiley. [Link](https://www.wiley-vch.de/en/areas-interest/mathematics-statistics/sampling-techniques-978-0-471-16240-7)
- Schelter, S., Lange, D., Schmidt, P., Celikel, M., Biessmann, F. and Grafberger, A. (2018). Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, 11(12). [Link](https://doi.org/10.14778/3229863.3229867)
