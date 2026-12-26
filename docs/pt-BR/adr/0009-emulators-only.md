[English](../../adr/0009-emulators-only.md) | **Português**

# 0009: Só armazenamento em nuvem emulado

**Status:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

Um lakehouse costuma viver em armazenamento de objetos, e uma pasta esconde os problemas dele. Mas um caso didático não pode exigir uma conta, e um computador com credenciais reais não pode conseguir usá-las por acidente.

## Decisão

O Amazon S3 roda no moto e o Azure Blob no Azurite, os dois em 127.0.0.1. Antes de qualquer biblioteca de nuvem ser importada, `isolate()` remove as credenciais reais e põe falsas no lugar. `Lake` recusa todo endereço remoto cujo endpoint não esteja neste computador. A chave pública de teste do Azurite não está escrita em lugar nenhum aqui: as duas bibliotecas a conhecem e só precisam da opção de emulador.

## Opções recusadas

- Imagens Docker: mais um programa para instalar.
- Google Cloud Storage: o Google publica uma bancada de testes para quem mantém as bibliotecas dele, não um pacote para usuários. O emulador no PyPI é trabalho de uma pessoa e se declara alfa.
- Uma conta gratuita de nuvem: exige cartão, e os números mudariam.

## Consequências

- O mesmo teste de integração roda nos dois emuladores.
- O teste do S3 faz parte da suíte normal. O do Azure é pulado, com o motivo, quando falta Node.js, o pacote ou a porta 10000.
- Permissões, limites, latência e custo de uma nuvem real continuam sem teste.

## O sinal de que é hora de mudar

Alguém quer rodar em uma conta real. Então troque a barreira em `Lake` por uma lista de permitidos, em uma mudança só para isso, e comece por uma conta de teste.

## Fontes

- Moto. *Server mode*. Official documentation. [Link](https://docs.getmoto.org/en/latest/docs/server_mode.html)
- Microsoft. *Install and run the Azurite emulator*. Microsoft Learn. [Link](https://learn.microsoft.com/en-us/azure/storage/common/storage-install-azurite)
- Google. *storage-testbench*. Official repository. [Link](https://github.com/googleapis/storage-testbench)
