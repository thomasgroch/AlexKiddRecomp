# Pesquisa de execução nativa x86-64

O [AppImage publicado](../packaging/linux-qemu/README.md) roda o host e os
módulos ARM64 via QEMU. Este documento acompanha um protótipo separado
para traduzir os módulos para x86-64 e executá-los diretamente.

## Trabalho ainda necessário

1. Gerar código x86-64 para os módulos ARM64, preservando ABI, TLS,
   estado de execução e transições entre o código do jogo e o host.
   O runtime atual executa os módulos diretamente: usa trampolins ARM64
   em `host/entry.S` e `gfx/nvn/nvn_{entry,thunks}.S`, contexto ARM64 de
   sinais em `host/dm_uc.h` e slots específicos do guest em `host/loader.c`.
   Trocar o compilador do host não traduz esses módulos.
2. Ligar o runtime nativo aos serviços de gráficos, entrada, áudio e saves.
   Antes do jogo, validar a chamada de ida e volta e o isolamento de TLS
   com um programa sintético. Depois validar a primeira fase sem QEMU,
   em sessão Linux real, com controle e áudio audível.
3. Implementar o contrato do pacote: `alexkidd --game-dir PASTA` abre os
   dados locais do usuário; o script passa `DM_ROMFS`, `DM_SAVE` e
   `DM_TEMP`. O formato definitivo da pasta depende do runtime nativo.
4. Empacotar só código redistribuível e suas licenças. Não incluir
   arquivos do jogo, chaves, módulos extraídos nem shaders derivados.

## Primeiro marco da ponte de CPU

`tools/smoke-native-bridge.py` usa só o módulo de instruções `a64.py` de um
checkout confiável do SwitchRecomp já instalado. O programa ARM64 de teste
é escrito neste repositório e não contém código do jogo. O teste não
executa instruções ARM diretamente, não usa QEMU e não abre dados do jogo.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/smoke-native-bridge.py \
  --switchrecomp /caminho/para/SwitchRecomp
```

Requer Linux x86-64, Clang com alvo AArch64, llvm-objcopy e um compilador C
nativo. O host compila o assembly sintético, traduz os blocos alcançáveis,
gera um ELF x86-64, verifica o cabeçalho e executa o ELF diretamente.
Verifica chamadas e retornos do código traduzido, uma chamada para o
host, isolamento dos dados locais por thread (TLS), operações de pilha,
branches e rejeição de acesso fora da memória. Instruções desconhecidas
falham explicitamente.

A ponte executa o programa sintético. Para executar o jogo ainda é
necessário carregar e relocar os módulos reais, mapear a memória do
guest, ligar as chamadas ao runtime e cobrir as instruções utilizadas.

## Empacotamento do protótipo

```sh
python3 tools/package-linux-x86-64.py --runtime /caminho/alexkidd \
  --version 1.0.0 --license /caminho/LICENSE
```

O script valida o cabeçalho ELF x86-64 e inclui executável, manifesto,
script e licenças. O CI testa esse contrato com um ELF sintético.
O catálogo público usa o AppImage do runtime QEMU.
