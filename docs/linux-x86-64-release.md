# Linux x86-64 nativo e RecompLauncher

**Status: sem release nativo.** O port que já chega à primeira fase executa
`dmhost` e os módulos ARM64 em QEMU. A RTX 3060 recebe Vulkan via Venus,
mas isso não torna nativo o código do jogo. A branch Linux não substitui
o port Android, o manifesto da raiz ou o fluxo de releases dele.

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

Isso prova uma ponte mínima, não a compatibilidade do jogo. Faltam carregar
e relocacionar os módulos reais, mapear a memória do guest, implementar
os pontos em que o guest chama o runtime e cobrir as instruções reais
observadas. O pacote do RecompLauncher continua aguardando o teste da
primeira fase sem QEMU.

## Preparação do catálogo (não publica)

```sh
python3 tools/package-linux-x86-64.py --runtime /caminho/alexkidd \
  --version 1.0.0 --license /caminho/LICENSE
```

A ferramenta verifica o cabeçalho ELF x86-64 e só coloca no tar o
executável, manifesto, script e licenças selecionadas. A verificação do
ELF não comprova execução nativa do jogo: o teste da fase sem QEMU é
obrigatório. Saves e cache ficam em `RECOMPLAUNCHER_DATA` e não no pacote.

Use **Settings → Developers → Developer tools → Add a build** em uma
instalação limpa. Teste jogar e manter o save ao atualizar. Quando houver
um build pronto, publique um release estável no GitHub e [envie a entrada
Linux separada](https://recomplauncher.com/submit?lang=pt-BR), com o padrão
`AlexKiddRecomp-v*-Linux-x86_64.tar.xz`. A listagem depende do catálogo.
Para os usuários que habilitaram atualização automática, cada versão
reconhecida com o mesmo padrão poderá aparecer após a verificação do
catálogo. Veja o [SDK oficial](https://github.com/elripalda/RecompLauncher/blob/main/docs/DEVELOPERS.md).
