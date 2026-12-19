# Candidato experimental com QEMU (validação local)

Este pacote de desenvolvimento é diferente da futura edição x86-64 nativa.
O processador do jogo ainda passa pelo QEMU e os gráficos usam Vulkan/Venus.
O manifesto Linux de teste fica nesta pasta, sem alterar o manifesto Android.

## Como testar

- Use **Settings → Developers → Developer tools → Add a build** e aponte
  para esta pasta. O modo de desenvolvimento não valida atualizações do catálogo.
- Selecione sua pasta de dados locais já preparados, com `RomFS/`, `mods/`
  e `shaders.dmsv`. Esses arquivos não fazem parte do pacote.
- O wrapper procura um runtime redistribuível em `runtime/` ao lado do
  manifesto. Para validar apenas o wrapper no devworkstation, defina
  `ALEX_KIDD_RUNTIME=/tmp/alexkidd-runtime` nas opções de lançamento.
- O jogo escreve em `RECOMPLAUNCHER_DATA`. Um teste de dois pacotes
  deve reutilizar esse diretório e verificar a existência do save e a
  abertura do jogo em ambos.

## Bloqueios antes do envio ao catálogo

1. Produzir um artefato versionado com o runtime gráfico ARM64, QEMU,
   bibliotecas ARM64 e Venus, a partir de fontes identificadas. Revisar
   as licenças e testar em Linux limpo, sem arquivos em `/tmp`.
2. Validar o pacote no modo Developer e testar a primeira fase com
   entrada e áudio, sem usar o ambiente preparado como dependência.
3. Publicar release estável com o padrão de asset Linux escolhido e
   enviar o projeto para revisão. Testar que o cliente recebe uma
   segunda versão pela atualização do catálogo, não só por troca
   manual de diretórios. Não marcar esta variante como nativa.

[Guia oficial](https://github.com/elripalda/RecompLauncher/blob/main/docs/DEVELOPERS.md)

## Resultado reproduzido no devworkstation

Em 18/12/2026, duas pastas de instalação separadas foram abertas pelo
programa indicado no manifesto, com Xvfb e o jogo real. Ambas renderizaram
com o runtime preparado no servidor e reutilizaram o diretório indicado
por `RECOMPLAUNCHER_DATA`, preservando um marcador de save. O teste não
usou o catálogo, não instalou dependências e não acionou o atualizador.

O runtime de referência usa QEMU 8.2.2, sysroot Ubuntu 24.04 ARM64 (glibc
2.39, SDL2 2.30 e Mesa/Venus 25.2.8), virgl no host e driver NVIDIA.
O artefato `linux-x86-64-qemu-dev` do CI inclui o `dmhost-graphics`
atual junto ao launcher. O QEMU, o sysroot ARM64 e o Venus continuam
externos e podem ser fornecidos pelo diretório `ALEX_KIDD_RUNTIME`.
