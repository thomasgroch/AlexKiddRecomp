# Alex Kidd Recomp para Linux x86-64

O AppImage e o tarball incluem QEMU, as bibliotecas ARM64, Mesa Virtio e
o servidor Venus. O código do jogo executa em QEMU e o Vulkan é enviado
à GPU do host pelo Venus. Requer Linux x86-64 com glibc 2.39, sessão X11
ou XWayland e um driver Vulkan compatível com Venus. A referência testada
é uma RTX 3060 com o driver NVIDIA. Em sessões PipeWire o pacote usa
as bibliotecas ARM64 incluídas para enviar áudio ao host.

## Jogar

Prepare os dados da sua cópia do jogo **1.1.0 (v65536)**. Use uma pasta
com `RomFS/`, `mods/` reescritos para Linux ARM64 e `shaders.dmsv`.
O [guia do runtime](https://github.com/thomasgroch/AlexKiddRecomp/blob/port/linux-arm64-runtime/docs/linux-arm64.md)
descreve essa preparação. O pacote inclui código e licenças e o jogador
fornece os dados.

No RecompLauncher, selecione essa pasta e pressione **Play**. Para iniciar
fora do launcher, passe a pasta como primeiro argumento ao AppImage
ou a `./play.sh` no tarball extraído.

Abra o menu com F1, Guide ou Start + Select. O menu permite ajustar
volume, zona morta, contador de FPS e sair. No Big Picture o jogo
inicia em tela cheia. O SDL2 do host detecta o controle e repassa a entrada
ao SDL2 dentro do QEMU. `RECOMPLAUNCHER_DATA` guarda saves, cache e logs.

## Dependências e fontes

Os arquivos `licenses/ubuntu-packages.tsv` e
`licenses/ubuntu-source-uris.txt` identificam os binários e os arquivos
fonte correspondentes. As licenças do sysroot ficam em
`runtime/sysroot/usr/share/doc` e `runtime/sysroot/usr/share/common-licenses`.
As fontes do Venus estão em `licenses/virglrenderer-source.txt`.
O inicializador do AppImage vem do [type2-runtime](https://github.com/AppImage/type2-runtime).
