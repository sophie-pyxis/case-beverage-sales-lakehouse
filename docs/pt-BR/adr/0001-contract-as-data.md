[English](../../adr/0001-contract-as-data.md) | **Português**

# 0001: O contrato é um arquivo e comanda as regras

**Status:** aceita; completada na versão 2 | **Arquiteta:** Sophie Pyxis

## Contexto

As regras estavam espalhadas pelas transformações, e ninguém sabia dizer o que a fonte tinha prometido. A versão 1 levou as regras para um arquivo, mas o código nunca lia a seção `rules`: mudar `negative_amount` não mudava nada.

## Decisão

Colunas, tipos, campos obrigatórios, regras de negócio e limites ficam em `src/beverage_lakehouse/contracts/sales.yml`. O código lê o arquivo a cada carga e recusa um arquivo que não consiga obedecer por inteiro: regra desconhecida, limite com erro de digitação ou tipo sem padrão estrito param a carga.

## Opções recusadas

- Verificações escritas em cada job: com o tempo elas divergem.
- Uma plataforma de qualidade: certa para dezenas de fontes, demais para uma.
- Ignorar entradas desconhecidas: um erro de digitação desligaria uma regra em silêncio.

## Consequências

- O dono da fonte consegue revisar o contrato.
- Três regras mudam com uma palavra cada, e há um teste para cada uma.
- Um tipo novo de regra ainda pede código. O contrato escolhe; não programa.
- O arquivo viaja dentro do pacote, então uma instalação normal funciona.

## O sinal de que é hora de mudar

Várias fontes precisam das mesmas regras, ou pessoas de fora do time precisam editá-las. Aí um padrão de contrato ou um registro central compensa.

## Fontes

- Schelter, S., Lange, D., Schmidt, P., Celikel, M., Biessmann, F. and Grafberger, A. (2018). Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, 11(12). [Link](https://doi.org/10.14778/3229863.3229867)
- ISO/IEC 25012:2008. *Data quality model*. [Link](https://www.iso.org/standard/35736.html)
