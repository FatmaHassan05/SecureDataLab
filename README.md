# Secure Data Lab ♡

A modular cryptography lab with a soft-pink "coquette" GUI (light + dark mode). Pure Python 3 - **no packages to install** (uses `tkinter`, which ships with Python).
All algorithms are implemented from scratch in `crypto_core.py`; `app.py` is the GUI.

## Run
```
python app.py
```
Keep `app.py` and `crypto_core.py` in the same folder. (Linux: `sudo apt install python3-tk` if tkinter is missing.)

## What is inside
| Page | What it does |
|---|---|
| **Algorithms** | S-DES, DES (shows the 16 round keys), RSA, Diffie-Hellman, MD5, SHA-1, DSS and the extra algorithm Vigenère. Pick an algorithm tile, type the input, press *Generate Keys / Encrypt / Decrypt / Hash / Sign / Verify*. Every run is a **step-by-step simulation** (play / pause / next / previous / speed). The tile **Pipeline** opens the chain builder. |
| **Pipeline** | Chain 2+ algorithms in one workflow (presets or build your own). Each step receives a standard payload (data + key/context + metadata) and passes its output to the next step; every stage is logged. *Reverse* decrypts and verifies hashes / signatures. |
| **Hybrid Lab** | Two hybrids with an animated data-flow diagram: **RSA + DES** and **Diffie-Hellman + DES**. |
| **File Vault** | Encrypt / decrypt any file (.txt required, binary files such as .pdf / .png / .docx also work) with DES, RSA+DES or DH+DES, with an optional SHA-1 / MD5 hash or DSS signature. Progress bar, clear errors (wrong key, tampered file), the recovered file is saved under its original name. |

The sun / moon switch (top right) toggles light and dark mode. On Windows a little bow follows the mouse.

## Pipeline how-to
1. Choose a preset (*Encrypt → Hash*, *Hash → Sign*, *DH → DES key → Encrypt*, *Layered cipher + MD5*) or add steps with the small buttons.
2. Reorder / remove steps with the arrow, ✕ and refresh buttons next to the chain list.
3. Fill the keys (DES key, S-DES 10-bit key, Vigenère key), type the input, press **Run Pipeline**.
4. The bundle appears in the *Bundle* box. Edit one character of it and press **Reverse** to see tampering detected.

Steps: `DES Encrypt`, `S-DES Encrypt`, `Vigenère Encrypt`, `RSA Encrypt`, `DH → DES key` (derives the key used by the next DES step), `MD5 Hash`, `SHA-1 Hash` (attach a digest), `DSS Sign` (attach a signature).
Example (Encrypt-then-Hash): `"Hello Lab"` → DES Encrypt → ciphertext → SHA-1 of the ciphertext → bundle `{ciphertext, digest}`.

## The two hybrids
* **RSA + DES** - a random 64-bit DES key encrypts the data; the DES key itself is encrypted with the receiver's RSA public key. The bundle is `{C, E(K)}`. Receiver: RSA-decrypt K with the private key, then DES-decrypt.
* **Diffie-Hellman + DES** - the sender picks a private `a`, sends `A = g^a mod p`; both sides compute the same secret `S` (`B^a = A^b mod p`); the DES key is the first 8 bytes of `SHA-1(S)`. The bundle is `{A, C}` - the secret and the key never travel.

## Extra algorithm: Vigenère (working steps)
1. Convert the message to byte values and repeat the key along the message.
2. Encrypt: `c[i] = (p[i] + k[i mod |k|]) mod 256`.
3. Decrypt: `p[i] = (c[i] - k[i mod |k|]) mod 256`.
The Algorithms page prints the alignment of message and key and the first bytes' arithmetic.

## Notes
* DSS and RSA/DH sizes are small on purpose (learning). Prime size is adjustable.
* Keys live in memory; use **Save Keys / Load Keys** in File Vault to decrypt in a later session (the key file contains private keys - don't publish it).
