[English](../../adr/0002-keep-returns-and-unknowns.md) | **Português**

# 0002: Manter devoluções e canais desconhecidos

**Status:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

Valores negativos são devoluções. Algumas vendas usam um canal que não existe nos dados de referência. Um inner join e um filtro `amount >= 0` removeriam os dois e aumentariam a venda líquida.

## Decisão

Manter as devoluções, com uma marca. Manter canais desconhecidos no grupo `unknown`. Mandar para a quarentena só as linhas ilegíveis ou que contradizem o contrato.

## Opções recusadas

- Descartar: os totais deixam de bater com a fonte.
- Falhar a carga: um canal novo pararia todos os relatórios.

## Consequências

- A venda líquida bate com a fonte.
- `unknown` fica visível até alguém completar os dados de referência, e essa é a intenção.
- O negócio pode mudar as duas escolhas no contrato.

## O sinal de que é hora de mudar

A participação de `unknown` cresce mês a mês. Então os dados de referência estão sem dono, e esse é o problema a resolver.

## Fontes

- Kimball, R. and Ross, M. (2013). *The data warehouse toolkit*, 3rd ed. Wiley. [Link](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/)
