[English](../../adr/0005-write-audit-publish.md) | **Português**

# 0005: Gravar, auditar, publicar

**Status:** aceita; substitui a [0004](0004-stop-the-release.md) | **Arquiteta:** Sophie Pyxis

## Contexto

Doze tabelas mudam em uma carga, mas o Delta Lake só torna atômico o commit de uma tabela. Quem abre duas tabelas durante a carga pode receber dois dias diferentes. Uma verificação depois da gravação não consegue recolher os números.

## Decisão

A carga acrescenta versões novas e não avisa ninguém. A auditoria relê essas versões do armazenamento. Depois, um commit na tabela `release` aponta para uma versão de cada tabela. O leitor abre primeiro o ponteiro e então exatamente aquelas versões. O ponteiro é trocado, e não estendido, então o Delta recusa uma carga que começou antes de outra ser publicada.

## Opções recusadas

- Pasta temporária e renomeação: armazenamento de objetos não renomeia uma pasta de forma atômica.
- Um catálogo com transações entre várias tabelas: resolve o mesmo problema, e precisa de um servidor.
- Só a versão mais nova de cada tabela: é o estado que os testes mostram misturado.
- Um lock durante a carga: os leitores esperariam, e um job morto ficaria com o lock.

## Consequências

- Uma queda em qualquer uma das 13 gravações deixa os leitores na versão antiga.
- Toda versão publicada pode ser relida pelo número, então dá para explicar um mês que mudou.
- O leitor precisa usar a porta certa: `open_release()`. Abrir a pasta pula a auditoria.
- Um VACUUM comum guarda os arquivos mais novos, que podem ser de uma carga recusada, e quebra a versão publicada. `clean()` protege as versões que as últimas publicações usam.

## O sinal de que é hora de mudar

Muitos times leem as tabelas com ferramentas próprias. Aí um catálogo que publica várias tabelas juntas vale o servidor.

## Fontes

- Ufford, M. (2017). *Whoops, the numbers are wrong! Scaling data quality @ Netflix*. DataWorks Summit, San Jose. [Link](https://www.slideshare.net/MichelleFUfford/scaling-data-quality-netflix-76917740)
- Apache Iceberg. *Branching and tagging: audit branch*. Official documentation. [Link](https://iceberg.apache.org/docs/latest/branching/)
- Berenson, H. et al. (1995). A critique of ANSI SQL isolation levels. *SIGMOD '95*. [Link](https://doi.org/10.1145/223784.223785)
- Adya, A. (1999). *Weak consistency: a generalized theory and optimistic implementations for distributed transactions*. PhD thesis, Massachusetts Institute of Technology, MIT-LCS-TR-786. [Link](https://dspace.mit.edu/handle/1721.1/149899)
- delta-rs. *Managing a table: vacuum*. Official documentation. [Link](https://delta-io.github.io/delta-rs/latest/usage/managing-tables/)
