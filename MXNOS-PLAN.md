# MxnOS — Kernel Plan (KIRO se OS kaise banega)

## 1. Kernel kya hota hai?
- OS ka core program. Computer on hote hi sabse pehle kernel chalta hai.
- Kaam: hardware se baat karna (screen, keyboard, memory) aur baaki programs ko services dena.
- Kernel ke bina OS nahi — baaki sab (shell, apps) kernel ke upar chalte hain.

## 2. Boot ka flow (computer on → kernel)
1. Power on → BIOS/UEFI hardware check karta hai.
2. Bootloader (GRUB) disk se kernel ko memory mein load karta hai.
3. Kernel start hota hai — pehle CPU setup (stack, protected mode), phir screen pe likhta hai.
4. Kernel ready → shell chalta hai, user commands type karta hai.

## 3. Kernel banane ke pieces
- `boot.s` (assembly, chhota ~30–50 lines): CPU ko boot mode mein set karta hai, phir kernel ko call karta hai. Har OS mein thoda assembly hota hai — Linux mein bhi.
- `kernel.kiro` (KIRO mein): asli kernel — screen, keyboard, memory, shell.
- Linker script: batata hai kernel memory mein kahan rakha jaye.
- GRUB + ISO: bootable image banata hai.
- QEMU: virtual machine — OS ko real laptop ko chhoye bina test karte hain.

## 4. Kernel hardware se kaise baat karta hai (no Python, no OS)
- Screen: VGA text buffer, address `0xB8000` — wahan character likho, screen pe dikhta hai.
- Keyboard: port `0x60` — key dabao, wahan se code aata hai.
- Memory: kernel khud track karta hai kaunsi memory free hai.
- Ye sab "memory-mapped I/O" aur "port I/O" kehte hain — interview mein ye words kaam aayenge.

## 5. Milestones
- M1: "Hello, MxnOS" — kernel boot hoke screen pe likhe (pehla proof).
- M2: Keyboard input — jo type karo, screen pe dikhe.
- M3: Shell — commands jaise `help`, `about`, `clear`.
- M4: Memory management — malloc/free jaisa simple allocator.
- M5 (aage): file system, multitasking — jab M1–M4 done ho.

## 6. KIRO ka role
- v0.3: language poori (functions, lists, input, len).
- Compiler: KIRO → machine code (native, no Python).
- Kernel KIRO mein likha jayega, compiler use machine code banayega, GRUB use boot karega.

## 7. Interview mein kaise explain karein (short version)
"I built my own language KIRO, then a compiler that turns KIRO into native machine code, then wrote a kernel in KIRO. GRUB loads the kernel, the kernel talks to hardware directly — VGA memory for the screen, port 0x60 for the keyboard — and runs a shell on top."
