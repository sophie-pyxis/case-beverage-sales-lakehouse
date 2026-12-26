**English** | [Português](pt-BR/references.md)

# Sources: beverage sales lakehouse

Every source supports a choice in this repository. Checked on 26 December 2026.

Two notes on how they were checked. The pages of iso.org refuse automated reading, so the ISO standards were confirmed at IEC, IEEE and the ISO committee that maintains them. The article by Helland was confirmed through its DOI record.

| Source | Type | What it supports here |
|---|---|---|
| Armbrust, M. et al. (2020). Delta Lake: high-performance ACID table storage over cloud object stores. *Proceedings of the VLDB Endowment*, 13(12). [Link](https://doi.org/10.14778/3415478.3415560) | Paper | Versions of a table through a log over object storage |
| Armbrust, M., Ghodsi, A., Xin, R. and Zaharia, M. (2021). Lakehouse: a new generation of open platforms that unify data warehousing and advanced analytics. *CIDR 2021*. [Link](https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf) | Paper | Files and warehouse in one platform |
| Schelter, S., Lange, D., Schmidt, P., Celikel, M., Biessmann, F. and Grafberger, A. (2018). Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, 11(12). [Link](https://doi.org/10.14778/3229863.3229867) | Paper | Declared checks on data, as in `audit.sql` |
| Raasveldt, M. and Mühleisen, H. (2019). DuckDB: an embeddable analytical database. *SIGMOD '19*. [Link](https://doi.org/10.1145/3299869.3320212) | Paper | An analytical engine inside the process |
| Berenson, H. et al. (1995). A critique of ANSI SQL isolation levels. *SIGMOD '95*. [Link](https://doi.org/10.1145/223784.223785) | Paper | Snapshot isolation: a reader keeps one version |
| Helland, P. (2012). Idempotence is not a medical condition. *Communications of the ACM*, 55(5). [Link](https://doi.org/10.1145/2160718.2160734) | Paper | A repeated message must be harmless |
| Adya, A. (1999). *Weak consistency: a generalized theory and optimistic implementations for distributed transactions*. PhD thesis, Massachusetts Institute of Technology, MIT-LCS-TR-786. [Link](https://dspace.mit.edu/handle/1721.1/149899) | PhD thesis | Optimistic writers that check for rivals at the end |
| Zaharia, M. (2014). *An architecture for fast and general data processing on large clusters*. PhD dissertation, University of California, Berkeley, UCB/EECS-2014-12. [Link](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2014/EECS-2014-12.html) | PhD dissertation | When one computer is not enough |
| ISO/IEC 25012:2008. *Data quality model*. [Link](https://www.iso.org/standard/35736.html) | Standard | Vocabulary of data quality |
| ISO 8601-1:2019. *Date and time: representations for information interchange, part 1: basic rules*. [Link](https://www.iso.org/standard/70907.html) | Standard | The only accepted form of a date |
| ISO/IEC 25010:2023. *Product quality model*. [Link](https://www.iso.org/standard/78176.html) | Standard | Names of the quality attributes |
| ISO/IEC/IEEE 42010:2022. *Architecture description*. [Link](https://www.iso.org/standard/74393.html) | Standard | Readers, concerns and views in the architecture document |
| Kimball, R. and Ross, M. (2013). *The data warehouse toolkit*, 3rd ed. Wiley. [Link](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/) | Book | Star schema and unknown members |
| Cochran, W. G. (1977). *Sampling techniques*, 3rd ed. Wiley. [Link](https://www.wiley-vch.de/en/areas-interest/mathematics-statistics/sampling-techniques-978-0-471-16240-7) | Book | Groups (strata) are described on their own |
| Race Disparity Unit, Cabinet Office (2020). *Ethnicity data: how similar or different are aggregated ethnic groups?* [Link](https://www.gov.uk/government/publications/ethnicity-data-how-similar-or-different-are-aggregated-ethnic-groups/ethnicity-data-how-similar-or-different-are-aggregated-ethnic-groups) | Government report | An aggregate can hide differences between groups |
| Ufford, M. (2017). *Whoops, the numbers are wrong! Scaling data quality @ Netflix*. DataWorks Summit, San Jose. [Link](https://www.slideshare.net/MichelleFUfford/scaling-data-quality-netflix-76917740) | Signed talk | Write, audit, publish in practice |
| Apache Iceberg. *Branching and tagging: audit branch*. Official documentation. [Link](https://iceberg.apache.org/docs/latest/branching/) | Official documentation | The same pattern with branches |
| Delta Lake. *Delta transaction log protocol*. [Link](https://github.com/delta-io/delta/blob/master/PROTOCOL.md) | Official specification | Commits, versions and conflicts |
| delta-rs. *Managing a table: vacuum*. Official documentation. [Link](https://delta-io.github.io/delta-rs/latest/usage/managing-tables/) | Official documentation | Why VACUUM can break time travel |
| delta-rs. *Object storage: AWS S3*. [Link](https://delta-io.github.io/delta-rs/latest/integrations/object-storage/s3/) | Official documentation | A locking provider for real Amazon S3 |
| Amazon Web Services. *Conditional writes*. Amazon S3 User Guide. [Link](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html) | Official documentation | The first conditional write wins |
| Moto. *Server mode*. Official documentation. [Link](https://docs.getmoto.org/en/latest/docs/server_mode.html) | Official documentation | The S3 emulator |
| Microsoft. *Install and run the Azurite emulator*. Microsoft Learn. [Link](https://learn.microsoft.com/en-us/azure/storage/common/storage-install-azurite) | Official documentation | The Blob emulator, its port and its installation |
| Google. *storage-testbench*. Official repository. [Link](https://github.com/googleapis/storage-testbench) | Official repository | Why there is no Google Cloud emulator here |
| Brown, S. *The C4 model for visualising software architecture*. [Link](https://c4model.com/) | Method | Context and container views |
| The Open Group (2022). *The TOGAF Standard, 10th Edition*. [Link](https://www.opengroup.org/togaf) | Framework | Phases where each document belongs |
| Nygard, M. (2011). Documenting architecture decisions. Cognitect. [Link](https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions) | Signed technical article | Form of the decision records |

## An article by the author

Pyxis, S. (2026). *Qualidade de dados: amostre os casos que o número global pode esconder* (in Portuguese). [Link](https://dev.to/sophie-pyxis/qualidade-de-dados-amostre-os-casos-que-o-numero-global-pode-esconder-3mpc). It gave the idea of the second limit, and one picture on the page comes from it.
