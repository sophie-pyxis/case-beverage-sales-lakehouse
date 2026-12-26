[English](../../adr/0007-three-destinations.md) | **Português**

# 0007: Três destinos gravados e contagens independentes

**Status:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

A versão 1 calculava duplicatas como linhas recebidas menos válidas menos recusadas. Essa equação é sempre verdadeira. Quando um teste dobrou as linhas na entrada, a auditoria viu só duplicatas e publicou.

## Decisão

Cada linha tem um lote e um número de linha. Ela termina em exatamente uma tabela gravada: válida, quarentena com todos os motivos, ou duplicata com a linha que ficou no lugar. As linhas do arquivo são contadas pelo módulo `csv` do Python antes de o banco vê-las. A auditoria conta cada tabela separadamente e procura linhas sem destino ou com dois.

## Opções recusadas

- Subtração: nunca erra, então nunca avisa.
- Contadores dentro do pipeline: herdam os bugs dele.
- Mandar todas as cópias para a quarentena: cópias inofensivas esconderiam os problemas de verdade.

## Consequências

- Uma linha perdida ou dobrada para a publicação.
- Duas versões diferentes da mesma venda no mesmo arquivo vão para a quarentena, porque ninguém sabe qual é a certa. A versão 1 escolhia pelo valor de um hash.
- Valores nunca são adivinhados: `2025` não é 1º de janeiro, e `10.005` não é arredondado.
- Linhas recusadas e duplicatas ocupam espaço.

## O sinal de que é hora de mudar

Um motivo aparece tanto que ninguém mais o lê. Então combine com a fonte e leve-o para o contrato.

## Fontes

- ISO/IEC 25012:2008. *Data quality model*. [Link](https://www.iso.org/standard/35736.html)
- ISO 8601-1:2019. *Date and time: representations for information interchange, part 1: basic rules*. [Link](https://www.iso.org/standard/70907.html)
