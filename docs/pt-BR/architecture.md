[English](../architecture.md) | **Português**

# Arquitetura: lakehouse de vendas de bebidas

## Quem lê o quê

A ISO/IEC/IEEE 42010 descreve uma arquitetura a partir dos leitores e de suas preocupações. Cada visão abaixo responde a um deles.

| Leitor | Pergunta | Visão |
|---|---|---|
| Diretoria de vendas | Posso confiar neste total? | [Depois do alarme](#depois-do-alarme) |
| Analista | O que posso cruzar? | [A estrela](#a-estrela) |
| Engenharia de dados | O que roda, e em que ordem? | [Contêineres](#contêineres), [Uma carga](#uma-carga) |
| Operação | Falhou de madrugada. E agora? | [Falha e recuperação](#falha-e-recuperação) |
| Principal architect | Quando este desenho deixa de servir? | [Quando trocar o motor](#quando-trocar-o-motor) |

### Contexto

![Pessoas enviam arquivos ou leem versões publicadas; ninguém lê uma tabela durante a gravação](../img/pt/context.svg)

### Contêineres

![Doze tabelas ganham uma versão nova, e mais um commit move os leitores](../img/pt/parts.svg)

### Uma carga

![A carga recusada gravou todos os arquivos, e o relatório não percebeu](../img/pt/publish.svg)

### Depois do alarme

![O mesmo alarme tem duas consequências](../img/pt/alarm.svg)

### A estrela

![Um fato e quatro dimensões](../img/pt/model.svg)

### Falha e recuperação

![Quatro falhas têm um só conserto: rodar a carga de novo](../img/pt/failures.svg)

![Só um estado do lote é visível para os leitores](../img/pt/life.svg)

### Quando trocar o motor

![Tempo de carga em três tamanhos](../img/pt/volume.svg)

![Três motores, escolhidos pela janela de tempo](../img/pt/choose.svg)

## As partes do código

| Módulo | Conhece | Não conhece |
|---|---|---|
| `contract.py`, `rules.py` | Regras e limites | Arquivos, tabelas, armazenamento |
| `sql/*.sql` | Linhas e somas | Onde as linhas estão guardadas |
| `store.py` | Delta Lake e endereços | O que é uma venda |
| `release.py` | Quais versões formam um conjunto | O que as tabelas significam |
| `pipeline.py` | A ordem das etapas | Os detalhes de cada etapa |
| `reader.py` | Como um relatório abre os dados | Como os dados foram feitos |

As regras ficam separadas do armazenamento porque as mesmas regras rodam em uma pasta, no S3 e no Azure Blob. Não há camada de interfaces entre eles: uma classe, `Lake`, basta, e uma segunda só acrescentaria nomes.

## Atributos de qualidade e suas evidências

Os nomes vêm da ISO/IEC 25010:2023. Atributo sem evidência é só desejo.

| Atributo | Como o desenho entrega | Evidência |
|---|---|---|
| Confiabilidade: tolerância a falhas | O leitor segue um ponteiro que se move por último | `test_a_crash_at_any_write_leaves_the_old_release_whole`, em cada uma das 13 gravações |
| Confiabilidade: recuperação | O conserto é sempre "rode de novo" | O mesmo teste carrega de novo depois de cada queda |
| Correção funcional | Duas contagens independentes e três somas iguais | `audit.sql`, verificações 1, 2 e 5 |
| Consistência para o leitor | Uma única leitura do ponteiro fixa todas as versões | `test_a_reader_during_five_loads_never_sees_a_mix`; 0 leituras misturadas em 244 no `timings.json` |
| Concorrência segura | O armazenamento recusa a segunda publicação | `test_exactly_one_of_four_simultaneous_publications_wins`, e o mesmo nos dois emuladores |
| Eficiência de desempenho | Tudo roda em um processo | 2.010.000 linhas em 6,67 s em um notebook |
| Segurança: confidencialidade | Endereço remoto sem endpoint local é recusado | `test_isolation.py` |
| Manutenibilidade | Uma regra de negócio é uma palavra em um arquivo | `test_each_rule_of_the_contract_changes_the_result` |
| Flexibilidade: instalação | Uma instalação normal traz contrato e SQL | `test_a_normal_install_contains_the_contract_and_the_sql` |

## O que os emuladores não mostram

| Assunto | Neste computador | Em uma nuvem real |
|---|---|---|
| Permissões | Qualquer chave abre tudo | Carga e leitura precisam de papéis separados |
| Latência | Menos de um décimo de segundo por tabela | Rede, distância e limitação de tráfego |
| Limites | Nenhum | Requisições por segundo e por prefixo |
| Custo | Nenhum | Versões antigas, requisições, tráfego |
| Escritores rivais no Amazon S3 | O emulador recusou o segundo | A documentação do delta-rs pede um provedor de lock no Amazon S3; siga-a |
| Azure Data Lake Storage Gen2 | O Azurite não oferece | Pastas e listas de acesso se comportam de outro modo |

## O caminho opcional para uma nuvem real

[`infra/aws/main.tf`](../../infra/aws/main.tf) descreve um bucket privado e duas políticas. A política de leitura abre só `gold/` e `release/`, então a quarentena continua privada. Os arquivos passam no `tofu validate`. Nunca foram aplicados, e ninguém deve supor que funcionem sem um ensaio em uma conta de teste.

Quatro coisas precisam mudar antes no código, de propósito e com revisão:

1. `Lake` recusa todo endereço que não seja local. Essa barreira precisa virar uma lista de buckets permitidos.
2. O provedor de lock para o Amazon S3 precisa ser configurado.
3. As chaves devem vir do papel da máquina, nunca de configurações.
4. `clean()` precisa rodar com agendamento. Uma regra do bucket que apague por idade destruiria a versão publicada.

## Relação com o TOGAF

O caso é um projeto pequeno, então toca só algumas fases do Architecture Development Method.

| Fase | Onde |
|---|---|
| A. Visão da arquitetura | README, *O problema em um minuto* |
| B, C e D. Negócio, sistemas de informação e tecnologia | As visões acima |
| E. Oportunidades e soluções | Registros de decisão, com as opções recusadas |
| G. Governança da implementação | A auditoria, os testes e o CI |
| H. Gestão de mudanças da arquitetura | *O sinal de que é hora de mudar*, em cada registro |

O BIAN é um modelo para bancos, por isso não é usado aqui.
