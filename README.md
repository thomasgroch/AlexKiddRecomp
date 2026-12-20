# Alex Kidd Recomp

Port comunitário de **Alex Kidd in Miracle World DX** para desktop, mantido
por [Thomas Dev](https://thomasdev.xyz/). O fork acrescenta um runtime
Linux com Vulkan, suporte a controles, menu próprio de ajustes e integração
com o RecompLauncher. O port Android original é de CowKillers.

[Releases do fork](https://github.com/thomasgroch/AlexKiddRecomp/releases) ·
[RecompLauncher](https://recomplauncher.com/game/alexkiddrecomp) ·
[Reportar problemas](https://github.com/thomasgroch/AlexKiddRecomp/issues)

<a href="https://recomplauncher.com/game/alexkiddrecomp"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a>

## 🎮 Como jogar no Linux

1. **Selecione seu arquivo `.nup`** com o jogo base do Switch e a atualização
   **1.1.0 (v65536)**. O RecompLauncher verifica a versão e prepara os dados
   do jogo para Linux.
2. **Se já tiver uma pasta `Linux-Recomp`**, selecione a pasta inteira com
   `RomFS/`, `mods/` para Linux ARM64 e `shaders.dmsv`. No Wolf, use um
   caminho que a sessão consiga acessar.
3. **Abra os ajustes** com **Esc**, **Guide** ou **Start + Select**. Use **X**
   no canto superior para voltar ao jogo. A aba **About** mostra os créditos
   e tem a opção **Quit to launcher**. O rodapé mostra versão e commit.

O AppImage inclui QEMU, SDL2 e Venus. O jogo executa código ARM64 em QEMU,
com Vulkan encaminhado à GPU do computador. Leia os
[requisitos e opções do pacote Linux](packaging/linux-qemu/README.md).

## 🖥️ Capturas do fork Linux

![Alex Kidd em Mt. Eternal executando no runtime Linux](screenshots/linux/mt-eternal.jpg)

![Aba Display da v0.6.0 com a proporção 48:9](screenshots/linux/display-v0.6.0.png)
![Aba About da v0.6.0 com os créditos e a identificação da build](screenshots/linux/about-v0.6.0.png)

O menu oferece 16:10, 16:9, 21:9, 32:9 e 48:9, com opções para manter a
proporção, recortar ou esticar a imagem. Em X11/XWayland, **Span displays**
pode ocupar uma fileira de monitores contíguos e alinhados. O [modo de câmera ultrawide experimental](packaging/linux-qemu/README.md#câmera-ultrawide-experimental-no-linux)
amplia a área de jogo em 21:9 no Linux. O menu gráfico também oferece presets,
saída de até 4K, apresentação Vulkan e anisotropia em GPUs compatíveis.

## Compilação e plataformas

| Alvo | Guia |
| --- | --- |
| Linux x86-64 com QEMU e Venus | [AppImage, tarball e catálogo](packaging/linux-qemu/README.md) |
| Linux ARM64 | [Runtime, preparação dos dados e diagnóstico](docs/linux-arm64.md) |
| Android ARM64 | [Instalação, compilação e assinatura do APK](docs/android-arm64.md) |
| macOS ARM64 | [Artefato de desenvolvimento](docs/macos-arm64.md) |
| Windows | Sem pacote executável publicado pelo fork. |

O CI valida o manifesto e o pacote Linux, compila os hosts e gera os
artefatos de cada alvo. [Perfis](profiles/README.md) · [Patches](patches/README.md) ·
[Pesquisa de execução nativa x86-64](docs/linux-x86-64-release.md)

### Publicação automática

Cada commit novo na linha principal de `main` roda todos os builds e
testes. Se passarem, o CI publica uma release estável com os artefatos e
`SHA256SUMS`. Um push com vários commits nessa linha gera uma release
por commit aprovado. PRs e execuções manuais comuns só validam o código.

A numeração começa em `v0.7.1` e conta os commits da linha principal
desde `linux-v0.7.0`. Uma falha reserva esse número para o mesmo commit.
Para tentar novamente, reexecute os jobs com falha ou execute o workflow
**CI** na `main` com o SHA em `release_commit`. O APK de release usa o
secret `ANDROID_SIGNING_KEY_JSON` e mantém um código de versão crescente.

## Créditos

- **Thomas Dev** mantém o fork e o port Linux.
- **CowKillers** criou o [port Android original e o Hide/Show](https://github.com/CowKillers/alex-kidd-in-miracle-world-dx-nx2android).
- **shirai91** mantém o [nx2android](https://github.com/shirai91/nx2android), base do runtime.
- **Jankenteam** desenvolveu Alex Kidd in Miracle World DX, publicado por **Merge Games**. Alex Kidd © **SEGA**.

Os pacotes deste fork distribuem o runtime. Cada jogador fornece sua própria
cópia, módulos preparados, shaders e dados do jogo.
