# Runtime Linux ARM64

O alvo sem janela compila o loader e a camada de serviços do nxnative como um
executável Linux arm64. Ele foi feito para diagnóstico de inicialização
com o backend gráfico sem janela e a saída de áudio silenciosa.
A execução usa módulos do Switch reescritos para a ABI de TLS do Linux.

## Compilar

Em Linux ARM64 com glibc, Python 3 e Clang, execute a partir da raiz
do fork.

```sh
git clone https://github.com/shirai91/nx2android
git -C nx2android checkout ba7499a1256cfc1bce1ddfbb0c00efd5f1893407
git -C nx2android apply ../patches/linux-arm64-headless.patch
python3 tools/build-linux-host.py nx2android
```

## Testar com seu próprio dump

Use o ExeFS e a RomFS da atualização 1.1.0 (v65536) extraídos localmente
pelo porter, conforme o guia de build Android. Defina `EXTRACT` como o
diretório `010025D01221A000_build/extract/v65536` da sua cópia e execute os
comandos no mesmo ambiente Python usado pelo porter.

```sh
mkdir -p build/linux-arm64/{mods,saves,temp}
export DM_TARGET=linux DM_GAME=010025D01221A000
export DM_GAMES_DIR="$PWD/profiles" DM_GAMES_FIRST=1
for module in main subsdk0 sdk; do
  python3 nx2android/nxnative/dm/tools/patch_nso.py \
    "$EXTRACT/ExeFS/$module" "$PWD/build/linux-arm64/mods" "$module"
done
DM_ROMFS="$EXTRACT/RomFS" DM_SAVE="$PWD/build/linux-arm64/saves" \
  DM_TEMP="$PWD/build/linux-arm64/temp" DM_AUDIO=0 \
  build/linux-arm64/dmhost build/linux-arm64/mods
```

## Compilar e rodar com janela

Em Linux ARM64, instale SDL2 (incluindo headers), `pkg-config`, `glslc` e
o driver Vulkan. Depois de aplicar o patch do host acima, aplique também o
patch de desktop.

```sh
git -C nx2android apply ../patches/linux-arm64-desktop.patch
python3 tools/build-linux-host.py nx2android --desktop --out build/linux-arm64-desktop
build/linux-arm64-desktop/dmhost --check-vulkan
```

Use o `shaders.dmsv` que o porter gerou para a mesma atualização. O runtime
usa a RomFS e os shaders do dump local e os módulos reescritos com
`DM_TARGET=linux`. Defina `SHADERS` como o caminho para o arquivo.

```sh
DM_ROMFS="$EXTRACT/RomFS" DM_VK_SHADERS="$SHADERS" \
  DM_SAVE="$PWD/build/linux-arm64/saves" DM_TEMP="$PWD/build/linux-arm64/temp" \
  build/linux-arm64-desktop/dmhost build/linux-arm64/mods
```

Setas movem o personagem. `Z`, `X`, `A`, `S`, `Q` e `W` são os
botões de ação, Enter é Plus e Shift direito é Minus. O primeiro controle
compatível com SDL2 é detectado ao conectar. A saída de áudio PCM usa
o dispositivo padrão do SDL2. O alvo também roda com `DM_AUDIO=0`.

**Linux x86-64.** O executável do CI é ARM64. O teste em x86-64 usa
`qemu-aarch64`, um sysroot ARM64 com SDL2 e Vulkan, e o driver Vulkan
software Mesa lavapipe. Essa configuração é experimental e o replay
gráfico pode ficar abaixo da velocidade necessária para jogar.
