[English](README.md) | **Português**

![Garrafas passam por um portal iluminado e saem por três faixas ao lado de um lago](docs/img/pt/hero.svg)

# Lakehouse de vendas de bebidas

Um lakehouse pequeno em que o leitor vê uma carga inteira e conferida, ou a anterior. Nunca algo no meio do caminho.

<!-- portfolio:top -->
[![Página interativa](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/pagina-interativa.svg)](https://sophie-pyxis.github.io/case-beverage-sales-lakehouse/pt/)
[![In English](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/in-english.svg)](https://sophie-pyxis.github.io/case-beverage-sales-lakehouse/)
[![Testes](https://img.shields.io/github/actions/workflow/status/sophie-pyxis/case-beverage-sales-lakehouse/ci.yml?branch=main&style=for-the-badge&label=testes&labelColor=0b0a09)](https://github.com/sophie-pyxis/case-beverage-sales-lakehouse/actions/workflows/ci.yml)
[![Licença MIT](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/licenca-mit.svg)](LICENSE)

<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">
<!-- /portfolio:top -->

> **Estudo de caso para mentoria.** Inspirado em desafios de contratação que fiz e em processos seletivos que conduzi, no setor de bebidas. Reescrito do zero com dados sintéticos e sem vínculo com nenhuma empresa. Tenho mais de 12 anos na área de dados, incluindo pesquisa, e já liderei e contratei times de dados.

> **Por que este repositório foi refeito.** Ele substitui uma versão anterior minha. Em 2026, refiz a arquitetura, o código, os testes e a documentação com os padrões que aprendi na prática e que hoje ensino em mentorias. O resultado é um case para estudar, apresentar e discutir.

**[Abrir a página interativa](https://sophie-pyxis.github.io/case-beverage-sales-lakehouse/pt/)**: quebre um lote você mesmo e veja o que o relatório mostra em cada momento.

## O problema em um minuto

Todo dia chega um arquivo de vendas. Ele traz cópias, valores ausentes, datas impossíveis, canais novos e linhas atrasadas. Duas coisas deixam um relatório errado sem que ninguém perceba:

1. **A verificação roda tarde demais.** As tabelas são sobrescritas primeiro e conferidas depois. Quando o alarme toca, o total errado já está no relatório.
2. **A conta sempre fecha.** Se duplicata é "o que sobrou", uma linha perdida parece uma duplicata.

A versão 1 deste repositório tinha as duas falhas. A versão 2 grava cada carga fora da vista, audita o que está em disco e publica com um único commit.

![Depois do mesmo alarme, um relatório mostra um total incompleto e o outro mostra o último total bom](docs/img/pt/alarm.svg)

## Como rodar

Você precisa de Python 3.12 ou mais novo. Sem conta em nuvem, sem Docker, sem Java, sem chave. A primeira execução baixa os pacotes Python.

```sh
make up        # gera um lote, carrega, audita, publica e responde a três perguntas
```

Sem `make`, em qualquer sistema, inclusive Windows:

```sh
python3 tasks.py up
```

| Comando | O que faz |
|---|---|
| `python3 tasks.py up` | O percurso completo, na pasta `var` |
| `python3 tasks.py s3` | O mesmo percurso em um Amazon S3 emulado |
| `python3 tasks.py azure` | O mesmo percurso em um Azure Blob emulado; precisa de Node.js |
| `python3 tasks.py demo` | O estudo: um lote bom, um quebrado e um consertado |
| `python3 tasks.py measure` | Tempo em três tamanhos e uma corrida entre leitores e cargas |
| `python3 tasks.py test` | Todos os testes |
| `python3 tasks.py lint` | Estilo, tipos e uma explicação para cada linha |
| `python3 tasks.py docs` | Figuras e página, nas duas línguas |

## Como funciona

![Doze tabelas ganham uma versão nova, e mais um commit decide se os leitores as veem](docs/img/pt/parts.svg)

O Delta Lake guarda todas as versões de uma tabela. Uma tabela pequena chamada `release` diz qual versão de cada tabela faz parte do mesmo conjunto. Uma carga acrescenta doze versões novas, e ninguém as vê. Quando a auditoria concorda, um commit muda o ponteiro.

![Todas as 20.100 linhas têm exatamente um destino](docs/img/pt/rows.svg)

## Decisões

| Registro | Decisão | Por quê |
|---|---|---|
| [0001](docs/pt-BR/adr/0001-contract-as-data.md) | O contrato comanda as regras | Uma regra muda sem mudar o código |
| [0002](docs/pt-BR/adr/0002-keep-returns-and-unknowns.md) | Manter devoluções e canais desconhecidos | Descartá-los esconde dinheiro |
| [0003](docs/pt-BR/adr/0003-rebuild-from-bronze.md) | Reconstruir silver e gold a partir do bronze | Repetir a carga não muda nada |
| [0004](docs/pt-BR/adr/0004-stop-the-release.md) | Parar a publicação quando uma verificação falha | Substituída pela 0005: parava tarde demais |
| [0005](docs/pt-BR/adr/0005-write-audit-publish.md) | Gravar, auditar, publicar | O leitor não pode ver o que ninguém conferiu |
| [0006](docs/pt-BR/adr/0006-delta-and-duckdb.md) | Delta Lake e DuckDB, sem Java | O caso precisa rodar em qualquer lugar com um comando |
| [0007](docs/pt-BR/adr/0007-three-destinations.md) | Três destinos gravados, contagens independentes | Uma subtração sempre fecha |
| [0008](docs/pt-BR/adr/0008-judge-batch-and-group.md) | Julgar o lote e cada região | Médias escondem grupos pequenos |
| [0009](docs/pt-BR/adr/0009-emulators-only.md) | Só armazenamento em nuvem emulado | Nenhuma conta pode ser tocada por acidente |

## Resultados

`make demo` repete as sete primeiras linhas em qualquer computador. As duas últimas dependem da máquina: vêm de `make measure` em macOS, Apple silicon, Python 3.15.

<!-- results -->
| Medida | Valor |
|---|---|
| Linhas recebidas = válidas + quarentena + duplicatas | 20.100 = 19.900 + 100 + 100 |
| Venda líquida da versão 1, igual em silver, fato e resumo | 1.225.728,66 |
| Depois do alarme, pela versão publicada | 1.225.728,66 |
| Depois do alarme, pelos arquivos mais novos | 1.529.274,20 |
| Linhas recusadas / linhas: lote inteiro; norte | 80 / 5.050; 80 / 603 |
| Venda líquida da versão 2, depois do conserto | 1.534.543,53 |
| Meses já publicados que mudaram na versão 2 | 6 |
| Leituras misturadas / leituras durante 20 cargas: versão publicada; arquivos mais novos | 0 / 244; 5 / 487 |
| Uma carga de 20.100; 201.000; 2.010.000 linhas | 0,26 s; 0,97 s; 6,67 s |
<!-- results -->

O total da versão publicada 1 é igual, até o centavo, ao que a versão 1 do código calculava com Spark.

## Limites

- A versão publicada protege só quem a abre. Quem abre a pasta de uma tabela vê dados que nenhuma auditoria aprovou.
- S3 e Azure Blob são emulados. Permissões, limites, latência e custo de uma nuvem real não foram testados.
- Os arquivos em [`infra/aws`](infra/aws/main.tf) foram validados com OpenTofu e **nunca aplicados**.
- Silver e gold são reconstruídos em memória a cada carga, então o histórico precisa caber em um computador.
- Uma linha com vírgula a mais ou a menos para o arquivo inteiro. Ela não vai para a quarentena.
- Um produto guarda só a descrição mais recente. Se o histórico importar, `dim_product` precisa de versões.

## Leia o código nesta ordem

1. [`contracts/sales.yml`](src/beverage_lakehouse/contracts/sales.yml): o que a fonte promete e o que o negócio decidiu.
2. [`pipeline.py`](src/beverage_lakehouse/pipeline.py): a ordem das etapas, que é o próprio desenho.
3. [`rules.py`](src/beverage_lakehouse/rules.py) e [`silver.sql`](src/beverage_lakehouse/sql/silver.sql): um destino para cada linha.
4. [`audit.sql`](src/beverage_lakehouse/sql/audit.sql): o portão.
5. [`release.py`](src/beverage_lakehouse/release.py) e [`store.py`](src/beverage_lakehouse/store.py): o ponteiro e as versões.
6. [`test_publication.py`](tests/test_publication.py): treze quedas, quatro rivais e um leitor que nunca para.

O código e os comentários estão em inglês; a página mostra a explicação de cada linha também em português.

## Para estudar

| Documento | Para quê |
|---|---|
| [Arquitetura](docs/pt-BR/architecture.md) | Visões por leitor, atributos de qualidade com evidência, o caminho para uma nuvem real |
| [Decisões](docs/pt-BR/adr) | Contexto, escolha, opções recusadas e o sinal de que é hora de mudar |
| [Guia de mentoria](docs/pt-BR/mentoring.md) | Perguntas para sênior, principal engineer e principal architect, e as mesmas ideias em outros repositórios |
| [Fontes](docs/pt-BR/references.md) | Artigos, teses, normas e documentação oficial, cada uma aberta |

<!-- portfolio:bottom -->
<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">

## Mais deste portfólio

<table><tr>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/azure-architecture-reference/blob/main/README.pt-BR.md"><img src="https://raw.githubusercontent.com/sophie-pyxis/azure-architecture-reference/main/docs/img/pt/hero.svg" width="100%" alt="Quatro ilhas flutuantes, uma por arquitetura; o porto se apaga e volta"></a><br><b><a href="https://github.com/sophie-pyxis/azure-architecture-reference/blob/main/README.pt-BR.md">Arquiteturas de referência na Azure</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-deforestation-monitoring/blob/main/README.pt-BR.md"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-deforestation-monitoring/main/docs/img/pt/hero.svg" width="100%" alt="Um satélite varre a borda de uma clareira em uma floresta à noite"></a><br><b><a href="https://github.com/sophie-pyxis/case-deforestation-monitoring/blob/main/README.pt-BR.md">Desmatamento por município</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-ml-scoring-api/blob/main/README.pt-BR.md"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-ml-scoring-api/main/docs/img/pt/hero.svg" width="100%" alt="Três cartas iguais voam até um mostrador aceso e sai um único selo"></a><br><b><a href="https://github.com/sophie-pyxis/case-ml-scoring-api/blob/main/README.pt-BR.md">API de escore de crédito</a></b></td>
</tr></table>

[Todos os projetos](https://github.com/sophie-pyxis/sophie-pyxis/blob/main/README.pt-BR.md#projetos-em-destaque) · [Site](https://sophie-pyxis.github.io/?lang=pt) · [LinkedIn](https://www.linkedin.com/in/sophie-pyxis/) · [Artigos](https://dev.to/sophie-pyxis)
<!-- /portfolio:bottom -->

## Licença e créditos

[MIT](LICENSE). Escrito por Sophie Pyxis. O trabalho vai direto para `main` em commits pequenos, e o CI confere cada um.
