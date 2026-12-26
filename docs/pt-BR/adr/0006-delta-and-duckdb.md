[English](../../adr/0006-delta-and-duckdb.md) | **Português**

# 0006: Delta Lake e DuckDB, sem Java

**Status:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

A versão 1 usava Spark. Em um computador sem Java, o primeiro comando terminava em um stack trace, e os testes levavam 25 segundos para sete casos. Os dados têm 20.100 linhas.

## Decisão

O pacote `deltalake` grava o formato aberto Delta a partir de Rust. O DuckDB roda o SQL dentro do processo Python. Os dois têm pacotes prontos para macOS, Linux e Windows, do Python 3.12 ao 3.15.

## Opções recusadas

- Spark: certo quando um computador não basta, e precisa de Java. Não ficou como segundo motor, porque um caminho sem testes é uma promessa sem prova.
- Arquivos Parquet puros: sem versões, não há para onde apontar.
- Apache Iceberg: tem branches de auditoria próprios; em Python precisa de um catálogo, mais uma coisa para rodar.
- pandas: tipos e memória são mais fracos para dinheiro exato.

## Consequências

- O total da primeira versão publicada é igual ao do Spark, até o centavo: 1.225.728,66.
- A execução precisa de três pacotes.
- A memória de um computador é o limite.
- As tabelas continuam em formato aberto. Lê-las com Spark deve funcionar e não foi testado aqui.

## O sinal de que é hora de mudar

A reconstrução perde a janela mesmo juntando só os lotes alterados. Então leve o SQL para um cluster e mantenha as tabelas.

## Fontes

- Armbrust, M. et al. (2020). Delta Lake: high-performance ACID table storage over cloud object stores. *Proceedings of the VLDB Endowment*, 13(12). [Link](https://doi.org/10.14778/3415478.3415560)
- Raasveldt, M. and Mühleisen, H. (2019). DuckDB: an embeddable analytical database. *SIGMOD '19*. [Link](https://doi.org/10.1145/3299869.3320212)
- Zaharia, M. (2014). *An architecture for fast and general data processing on large clusters*. PhD dissertation, University of California, Berkeley, UCB/EECS-2014-12. [Link](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2014/EECS-2014-12.html)
