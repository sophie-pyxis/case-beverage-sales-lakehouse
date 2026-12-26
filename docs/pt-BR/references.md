[English](../references.md) | **Português**

# Fontes: lakehouse de vendas de bebidas

Cada fonte sustenta uma escolha deste repositório. Conferidas em 26 de dezembro de 2026.

Duas notas sobre a conferência. As páginas de iso.org recusam leitura automática, então as normas ISO foram confirmadas na IEC, no IEEE e no comitê ISO responsável. O artigo de Helland foi confirmado pelo registro do DOI.

| Fonte | Tipo | O que sustenta aqui |
|---|---|---|
| Armbrust, M. et al. (2020). Delta Lake: high-performance ACID table storage over cloud object stores. *Proceedings of the VLDB Endowment*, 13(12). [Link](https://doi.org/10.14778/3415478.3415560) | Artigo revisado | Versões de uma tabela por meio de um log sobre armazenamento de objetos |
| Armbrust, M., Ghodsi, A., Xin, R. and Zaharia, M. (2021). Lakehouse: a new generation of open platforms that unify data warehousing and advanced analytics. *CIDR 2021*. [Link](https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf) | Artigo revisado | Arquivos e data warehouse em uma plataforma |
| Schelter, S., Lange, D., Schmidt, P., Celikel, M., Biessmann, F. and Grafberger, A. (2018). Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, 11(12). [Link](https://doi.org/10.14778/3229863.3229867) | Artigo revisado | Verificações declaradas sobre dados, como em `audit.sql` |
| Raasveldt, M. and Mühleisen, H. (2019). DuckDB: an embeddable analytical database. *SIGMOD '19*. [Link](https://doi.org/10.1145/3299869.3320212) | Artigo revisado | Um motor analítico dentro do processo |
| Berenson, H. et al. (1995). A critique of ANSI SQL isolation levels. *SIGMOD '95*. [Link](https://doi.org/10.1145/223784.223785) | Artigo revisado | Snapshot isolation: o leitor fica com uma versão |
| Helland, P. (2012). Idempotence is not a medical condition. *Communications of the ACM*, 55(5). [Link](https://doi.org/10.1145/2160718.2160734) | Artigo revisado | Uma mensagem repetida precisa ser inofensiva |
| Adya, A. (1999). *Weak consistency: a generalized theory and optimistic implementations for distributed transactions*. PhD thesis, Massachusetts Institute of Technology, MIT-LCS-TR-786. [Link](https://dspace.mit.edu/handle/1721.1/149899) | Tese de doutorado | Escritores otimistas que verificam rivais no fim |
| Zaharia, M. (2014). *An architecture for fast and general data processing on large clusters*. PhD dissertation, University of California, Berkeley, UCB/EECS-2014-12. [Link](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2014/EECS-2014-12.html) | Tese de doutorado | Quando um computador não basta |
| ISO/IEC 25012:2008. *Data quality model*. [Link](https://www.iso.org/standard/35736.html) | Norma | Vocabulário de qualidade de dados |
| ISO 8601-1:2019. *Date and time: representations for information interchange, part 1: basic rules*. [Link](https://www.iso.org/standard/70907.html) | Norma | A única forma aceita de data |
| ISO/IEC 25010:2023. *Product quality model*. [Link](https://www.iso.org/standard/78176.html) | Norma | Nomes dos atributos de qualidade |
| ISO/IEC/IEEE 42010:2022. *Architecture description*. [Link](https://www.iso.org/standard/74393.html) | Norma | Leitores, preocupações e visões no documento de arquitetura |
| Kimball, R. and Ross, M. (2013). *The data warehouse toolkit*, 3rd ed. Wiley. [Link](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/) | Livro | Esquema estrela e membros desconhecidos |
| Cochran, W. G. (1977). *Sampling techniques*, 3rd ed. Wiley. [Link](https://www.wiley-vch.de/en/areas-interest/mathematics-statistics/sampling-techniques-978-0-471-16240-7) | Livro | Grupos (estratos) descritos separadamente |
| Race Disparity Unit, Cabinet Office (2020). *Ethnicity data: how similar or different are aggregated ethnic groups?* [Link](https://www.gov.uk/government/publications/ethnicity-data-how-similar-or-different-are-aggregated-ethnic-groups/ethnicity-data-how-similar-or-different-are-aggregated-ethnic-groups) | Relatório de governo | Um agregado pode esconder diferenças entre grupos |
| Ufford, M. (2017). *Whoops, the numbers are wrong! Scaling data quality @ Netflix*. DataWorks Summit, San Jose. [Link](https://www.slideshare.net/MichelleFUfford/scaling-data-quality-netflix-76917740) | Palestra assinada | Gravar, auditar e publicar na prática |
| Apache Iceberg. *Branching and tagging: audit branch*. Official documentation. [Link](https://iceberg.apache.org/docs/latest/branching/) | Documentação oficial | O mesmo padrão com branches |
| Delta Lake. *Delta transaction log protocol*. [Link](https://github.com/delta-io/delta/blob/master/PROTOCOL.md) | Especificação oficial | Commits, versões e conflitos |
| delta-rs. *Managing a table: vacuum*. Official documentation. [Link](https://delta-io.github.io/delta-rs/latest/usage/managing-tables/) | Documentação oficial | Por que o VACUUM pode quebrar versões antigas |
| delta-rs. *Object storage: AWS S3*. [Link](https://delta-io.github.io/delta-rs/latest/integrations/object-storage/s3/) | Documentação oficial | Um provedor de lock para o Amazon S3 real |
| Amazon Web Services. *Conditional writes*. Amazon S3 User Guide. [Link](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html) | Documentação oficial | A primeira gravação condicional vence |
| Moto. *Server mode*. Official documentation. [Link](https://docs.getmoto.org/en/latest/docs/server_mode.html) | Documentação oficial | O emulador de S3 |
| Microsoft. *Install and run the Azurite emulator*. Microsoft Learn. [Link](https://learn.microsoft.com/en-us/azure/storage/common/storage-install-azurite) | Documentação oficial | O emulador de Blob, a porta e a instalação |
| Google. *storage-testbench*. Official repository. [Link](https://github.com/googleapis/storage-testbench) | Repositório oficial | Por que não há emulador do Google Cloud aqui |
| Brown, S. *The C4 model for visualising software architecture*. [Link](https://c4model.com/) | Método | Visões de contexto e de contêineres |
| The Open Group (2022). *The TOGAF Standard, 10th Edition*. [Link](https://www.opengroup.org/togaf) | Framework | Fases a que cada documento pertence |
| Nygard, M. (2011). Documenting architecture decisions. Cognitect. [Link](https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions) | Artigo técnico assinado | Formato dos registros de decisão |

## Um artigo da autora

Pyxis, S. (2026). *Qualidade de dados: amostre os casos que o número global pode esconder*. [Link](https://dev.to/sophie-pyxis/qualidade-de-dados-amostre-os-casos-que-o-numero-global-pode-esconder-3mpc). Dele veio a ideia do segundo limite, e uma imagem da página é de lá.
