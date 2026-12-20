# Android ARM64

O port Android original é de [CowKillers](https://github.com/CowKillers/alex-kidd-in-miracle-world-dx-nx2android).
O fork usa o identificador `xyz.thomasdev.alexkiddrecomp` e assinatura
própria. Consulte as [releases do fork](https://github.com/thomasgroch/AlexKiddRecomp/releases)
para o APK no formato `AlexKiddRecomp-*-android-arm64.apk`.

## Instalação

Requer Android ARM64, Vulkan 1.2+, timeline semaphores e um driver
compatível com as texturas do jogo. O Galaxy S23 com Adreno 740 foi
usado nas capturas históricas do port de CowKillers.

Instale o APK e copie o pacote de dados preparado da sua cópia da versão
Switch **1.1.0 (v65536)** para a pasta do aplicativo.

```text
Android/data/xyz.thomasdev.alexkiddrecomp/files/
├── RomFS/
├── mods/
├── shaders.dmsv
├── env.txt
└── nx2a-data.json
```

Os módulos e shaders precisam ser preparados para o runtime Android.
O log fica em `files/log.txt` e é movido para `log.prev.txt` no próximo
início. Os saves ficam no armazenamento do aplicativo.

## Compilar o host e empacotar

Use Python 3, Android NDK **27.2.12479018** e o perfil deste fork. A partir
da raiz do Alex Kidd Recomp, compile o host com a revisão usada no CI.

```sh
git clone https://github.com/shirai91/nx2android
git -C nx2android checkout ba7499a1256cfc1bce1ddfbb0c00efd5f1893407
git -C nx2android apply ../patches/hide.patch
DM_GAMES_DIR="$PWD/profiles" DM_GAMES_FIRST=1 \
  python3 nx2android/nxnative/dm/android/build.py --game 010025D01221A000 \
  --ndk "$ANDROID_HOME/ndk/27.2.12479018" --out "$PWD/build/android" --lib --release
```

O resultado é `build/android/libdmhost.so`. Para empacotar o APK com o
tema e as licenças, use o comando `mkapk.py` da etapa
**Empacotar e verificar APK** no [workflow Android](../.github/workflows/ci.yml).

O CI usa assinatura temporária para artefatos de teste. Uma tag
`vX.Y.Z` gera um rascunho de release com a assinatura configurada no
secret `ANDROID_SIGNING_KEY_JSON`. Uma atualização do APK precisa manter
o identificador de pacote, o certificado e um versionCode maior.

## Editor de layout e histórico

O [patch Hide/Show de CowKillers](../patches/README.md) acrescenta
**Hide** e **Show all** ao editor de layout. Abra o menu de pausa,
selecione **Gamepad → Edit layout** e salve as alterações.

Veja as [notas do launcher original](../RELEASE_NOTES-launcher-0.2.md) e as
[capturas históricas do Galaxy S23](../screenshots/).
