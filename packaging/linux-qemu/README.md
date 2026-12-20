# Alex Kidd Recomp para Linux x86-64

O AppImage e o tarball incluem QEMU, as bibliotecas ARM64, Mesa Virtio e
o servidor Venus. O código do jogo executa em QEMU e o Vulkan é enviado
à GPU do host pelo Venus. Requer Linux x86-64 com glibc 2.39, sessão X11
ou XWayland e um driver Vulkan compatível com Venus. A referência testada
é uma RTX 3060 com o driver NVIDIA. Em sessões PipeWire o pacote usa
as bibliotecas ARM64 incluídas para enviar áudio ao host.

## 🎮 Guia rápido

No RecompLauncher, selecione um **`.nup` sem criptografia** com o jogo base
e a atualização **1.1.0 (v65536)**. A preparação verifica os identificadores
dos módulos ExeFS e a integridade dos arquivos extraídos. Ela monta a RomFS,
prepara os módulos para Linux ARM64 e gera os shaders Vulkan localmente.
Os dados preparados ficam em `recompdata/prepared/` e são reutilizados
ao jogar ou atualizar. Reserve espaço para a RomFS e os arquivos gerados.

Se já tiver os dados preparados, use a mesma pasta `Linux-Recomp` de antes:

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

O jogo abre em **tela cheia, com enquadramento 16:9** por padrão. Pressione **Esc**, **Guide** ou **Start + Select**
para abrir os ajustes. Clique em **X** para fechar o menu. A aba **About**
mostra os créditos e oferece **Quit to launcher**. O rodapé informa a versão
e o commit da build. Troque de aba com **L/R** no controle ou
**Page Up/Page Down** no teclado. O direcional navega, **A** confirma
e **B** ou **Esc** volta ao jogo. O controle compatível com SDL é
detectado automaticamente, inclusive ao conectar durante a sessão.
**F1** continua disponível como atalho alternativo.

- **Display** oferece os presets **Balanced**, **Performance** e **Quality**,
  tela cheia, altura da janela de 720p a 2160p, proporção de saída e escala.
  **Output aspect** oferece **Auto**, **16:9**, **16:10** (Steam Deck),
  **21:9**, **32:9** e **48:9**. **Fit** mantém a proporção do jogo com barras
  quando necessário. **Crop** preenche a área e corta as bordas da
  imagem. **Stretch** estica a imagem para preencher a área.
- **Span displays** usa uma janela sem bordas que ocupa uma fileira
  horizontal de monitores contíguos, alinhados e com a mesma altura
  no X11. É possível usar **48:9** em uma área de três monitores 16:9.
  A saída parte do enquadramento original da câmera do jogo. A opção
  **Crop** pode cortar elementos do HUD.
- **Graphics** ajusta apresentação Vulkan, filtro de saída, anisotropia e
  contador de FPS. O filtro anisotrópico usa até 8× em texturas compatíveis,
  de acordo com o limite da GPU.
- **Audio** ajusta volume em passos de 5% e silencia sem perder o volume.
- **Controls** ajusta a zona morta, o mapeamento A/B/X/Y por posição ou
  letra e a inversão vertical dos analógicos. Também restaura os padrões
  e fecha o jogo.

### Câmera ultrawide experimental no Linux

No RecompLauncher, selecione **Enquadramento da câmera → Ultrawide
(21:9 experimental)** antes de jogar. Em execução direta, passe
`--ultrawide` depois do caminho da pasta preparada.

```sh
./AlexKiddRecomp-v0.7.0-Linux-x86_64.AppImage /caminho/Linux-Recomp --ultrawide
```

Use **Display → Scaling → Fit** e **Output aspect → Auto** no menu do jogo.
O modo amplia a área que a câmera renderiza em 21:9 e mantém a proporção
da imagem. A área interna da imagem é 1890×810, e a janela pode apresentá-la
em resoluções de saída maiores. Telas com outra proporção podem ter barras.
Os dados da cópia original da versão Switch 1.1.0 são usados diretamente.
O modo é experimental e pode expor limites do cenário ou de animações
projetadas para 16:9.

No X11, o menu desenha a seleção sem esperar um novo quadro do jogo.
Os ajustes ficam no diretório de dados e a v0.6.0 reaproveita as preferências
das versões anteriores. A escala inteira usa o maior múltiplo que cabe
na tela e mantém a proporção em telas menores que a imagem original.

**Quality** seleciona 2160p no modo janela, filtro linear e anisotropia.
**Performance** seleciona 720p, filtro nearest e apresentação imediata
quando disponível. **Balanced** usa 720p, filtro linear e apresentação
automática. A janela é centralizada e tem tamanho limitado à área útil da tela.
Em tela cheia, a resolução de saída acompanha a sessão gráfica.
Para usar 4K em tela cheia, configure a sessão gráfica em 3840 × 2160.
A escala de saída usa a imagem renderizada na resolução original do jogo.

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
arquivos que a atualização substitui. O launcher inclui o arquivo
`settings.cfg` e a pasta `saves/` nos backups. Os logs `game.log`,
`venus.log` e `controller.log` ficam no mesmo diretório de dados.
Fora do launcher, o pacote usa `$XDG_DATA_HOME/alex-kidd-recomp-qemu`
ou `~/.local/share/alex-kidd-recomp-qemu`.
