[English](../../adr/0004-stop-the-release.md) | **Português**

# 0004: Uma verificação que falha para a publicação

**Status:** substituída pela [0005](0005-write-audit-publish.md) | **Arquiteta:** Sophie Pyxis

## Contexto

Relatórios podem mostrar números de uma carga quebrada antes de alguém ver o alerta.

## Decisão

Rodar oito verificações depois do gold. Qualquer falha gera um erro.

## Opções recusadas

- Só avisar: depois de uma semana ninguém lê os avisos.

## Consequências

- Alguém precisa estar de plantão para a fonte.
- **A falha:** as tabelas já foram sobrescritas quando a verificação falha. O processo para; o número errado fica.

## O sinal de que é hora de mudar

Veio com o primeiro teste que leu o relatório depois do alarme: ele mostrava 150,00, e o último total bom era 100,00.

## Fontes

- Schelter, S., Lange, D., Schmidt, P., Celikel, M., Biessmann, F. and Grafberger, A. (2018). Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, 11(12). [Link](https://doi.org/10.14778/3229863.3229867)
