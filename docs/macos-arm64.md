# Host de desenvolvimento macOS ARM64

O CI gera um artefato para Apple Silicon com o alvo `DM_TARGET=apple`.
Para preparar a RomFS local e os shaders Metal, use seu dump, a versão
1.1.0 do jogo e o Metal Toolchain do Xcode. Consulte os passos de
[build Mac no nxnative](https://github.com/seedds/nxnative/blob/main/docs/development.md#a-mac-only-build-for-development).

O artefato é de desenvolvimento. A instalação pelo RecompLauncher e o
menu desta versão são documentados no [guia Linux](../packaging/linux-qemu/README.md).
