# Alex Kidd Recomp para Linux x86-64

O AppImage e o tarball incluem QEMU, as bibliotecas ARM64, Mesa Virtio e
o servidor Venus. O código do jogo executa em QEMU e o Vulkan é enviado
à GPU do host pelo Venus. Requer Linux x86-64 com glibc 2.39, sessão X11
ou XWayland e um driver Vulkan compatível com Venus. A referência testada
é uma RTX 3060 com o driver NVIDIA. Em sessões PipeWire o pacote usa
as bibliotecas ARM64 incluídas para enviar áudio ao host.

## 🎮 Guia rápido

1. 🎮 Use sua própria cópia de **Alex Kidd in Miracle World DX para Nintendo
   Switch**, com a atualização **1.1.0 (v65536)**. O NSP do jogo base e o NSP
   da atualização são as fontes para preparar os dados.
2. 📦 Separe os dados já extraídos dessa versão. Use **ExeFS** para preparar
   os módulos Linux ARM64 e reúna estes itens em uma única pasta. Consulte o
   [guia de preparação](https://github.com/thomasgroch/AlexKiddRecomp/blob/port/linux-arm64-runtime/docs/linux-arm64.md).

   ```text
   Linux-Recomp/
   ├── RomFS/
   ├── mods/
   │   ├── main.patched.bin
   │   ├── subsdk0.patched.bin
   │   └── sdk.patched.bin
   └── shaders.dmsv
   ```

3. 📂 Quando o RecompLauncher solicitar os dados, selecione a **pasta
   `Linux-Recomp`**. No Wolf, use o caminho da pasta dentro da sessão.
   Uma cópia em armazenamento local reduz a espera de leitura em
   comparação com um volume de rede.
4. ▶️ Fora do launcher, passe a pasta como primeiro argumento ao AppImage
   ou a `./play.sh` no tarball extraído. Esses executáveis também aceitam o
   caminho de `shaders.dmsv` se os diretórios estiverem ao lado dele.

O AppImage fornece o runtime. A pasta preparada contém os dados que você
fornece ao jogar.

## ⚙️ Ajustes e desempenho

O jogo abre em **tela cheia**. Pressione **Esc**, **Guide** ou **Start + Select**
para abrir os ajustes. Troque de aba com **L/R** no controle ou
**Page Up/Page Down** no teclado. O direcional navega, **A** confirma
e **B** ou **Esc** volta ao jogo. O controle compatível com SDL é
detectado automaticamente, inclusive ao conectar durante a sessão.
**F1** continua disponível como atalho alternativo.

- **Display** ajusta tela cheia, tamanho da janela, apresentação Vulkan,
  escala da imagem, filtro de saída e contador de FPS.
- **Audio** ajusta volume em passos de 5% e silencia sem perder o volume.
- **Controls** ajusta a zona morta, o mapeamento A/B/X/Y por posição ou
  letra e a inversão vertical dos analógicos. Também restaura os padrões
  e fecha o jogo.

Os ajustes ficam no diretório de dados. A v0.4.0 lê as preferências da
v0.3.0. A escala inteira usa o maior múltiplo que cabe na tela e mantém
a proporção em telas menores que a imagem original.

**Auto** prefere Vulkan mailbox quando o driver oferece esse modo e usa
VSync como alternativa. **Low latency** pede apresentação imediata (que
pode causar tearing) e **VSync** mantém FIFO.

O pacote QEMU usa transferências NEON para os buffers Vulkan que
circulam entre o jogo e o Venus. O perfil de CPU evita as instruções
MOPS que causavam lentidão e falhas na transição de vídeos.
A resolução interna do jogo é independente do tamanho da janela.
A execução de código ARM64 via QEMU continua consumindo CPU e o desempenho
varia com a cena, driver e sessão gráfica.

## Dependências e fontes

Os arquivos `licenses/ubuntu-packages.tsv` e
`licenses/ubuntu-source-uris.txt` identificam os binários e os arquivos
fonte correspondentes. As licenças do sysroot ficam em
`runtime/sysroot/usr/share/doc` e `runtime/sysroot/usr/share/common-licenses`.
As fontes do QEMU empacotado ficam em `licenses/qemu-source-uris.txt`.
As fontes do Venus estão em `licenses/virglrenderer-source.txt`.
O inicializador do AppImage vem do [type2-runtime](https://github.com/AppImage/type2-runtime).

## Atualizações pelo RecompLauncher

Mantenha o padrão `AlexKiddRecomp-*-Linux-x86_64.AppImage` nas releases
Linux do fork. A ficha usa esse padrão para localizar o AppImage.

O aplicativo atualiza a instalação quando o catálogo aprova a versão e
a atualização automática está ligada. No Wolf, abra **Settings → Updates**
para conferir a opção global ou **Manage → Update automatically** para
conferir a configuração do Alex Kidd. Um link de download novo na página
do jogo pode aparecer antes de o catálogo usado pelo aplicativo oferecer
a mesma versão para atualização.

Os saves e os ajustes ficam em `RECOMPLAUNCHER_DATA`, separados dos
arquivos que a atualização substitui. O AppImage usa o atualizador
do RecompLauncher quando é instalado por ele.
