"""
Bot Discord rekomendasi manhwa (sesuai artikel).

Perintah di server Discord:
    !rekomendasi <judul>   -> 5 rekomendasi dengan Cosine Similarity
    !euclidean <judul>     -> 5 rekomendasi dengan Euclidean Distance
    !bandingkan <judul>    -> hasil kedua metode berdampingan
    !bantuan               -> daftar perintah

Token bot dibaca dari variabel lingkungan DISCORD_TOKEN atau file .env
(lihat .env.example). Token TIDAK boleh ditulis langsung di kode.
"""

import os
from pathlib import Path

import discord
from discord.ext import commands

from rekomendasi.recommender import ManhwaRecommender


def baca_token() -> str | None:
    token = os.getenv("DISCORD_TOKEN")
    env = Path(__file__).parent / ".env"
    if not token and env.exists():
        for baris in env.read_text(encoding="utf-8").splitlines():
            if baris.strip().startswith("DISCORD_TOKEN="):
                token = baris.split("=", 1)[1].strip().strip('"')
    return token


print("Memuat model rekomendasi...")
model = ManhwaRecommender()
print(f"Model siap: {len(model.df)} manhwa.")

intents = discord.Intents.default()
intents.message_content = True  # aktifkan juga "Message Content Intent" di Developer Portal
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)


def buat_embed(judul: str, metode: str) -> discord.Embed:
    asal, hasil = model.rekomendasi(judul, metode, 5)
    if asal is None:
        saran = model.saran_judul(judul)
        teks = "Coba periksa ejaannya."
        if saran:
            teks += "\nMungkin maksud Anda:\n" + "\n".join(f"• {s}" for s in saran)
        return discord.Embed(title=f'Judul "{judul}" tidak ditemukan', description=teks,
                             color=discord.Color.red())

    nama = "Cosine Similarity" if metode == "cosine" else "Euclidean Distance"
    ket = "skor makin besar = makin mirip" if metode == "cosine" else "jarak makin kecil = makin mirip"
    genre_asal = model.df.at[model.cari_judul(asal), "genres"].replace(",", ", ")
    emb = discord.Embed(title=f"Rekomendasi untuk {asal}",
                        description=f"Genre: {genre_asal or '-'}\nMetode: **{nama}** ({ket})",
                        color=discord.Color.blurple() if metode == "cosine" else discord.Color.orange())
    for r in hasil:
        emb.add_field(name=f"{r.peringkat}. {r.judul}",
                      value=f"Skor: `{r.skor:.4f}` · {r.status}\nGenre: {r.genre or '-'}",
                      inline=False)
    return emb


@bot.event
async def on_ready():
    print(f"Bot aktif sebagai {bot.user}")


@bot.command(name="rekomendasi")
async def rekomendasi(ctx, *, judul: str):
    await ctx.send(embed=buat_embed(judul, "cosine"))


@bot.command(name="euclidean")
async def euclidean(ctx, *, judul: str):
    await ctx.send(embed=buat_embed(judul, "euclidean"))


@bot.command(name="bandingkan")
async def bandingkan(ctx, *, judul: str):
    await ctx.send(embed=buat_embed(judul, "cosine"))
    await ctx.send(embed=buat_embed(judul, "euclidean"))


@bot.command(name="bantuan")
async def bantuan(ctx):
    await ctx.send(
        "**Perintah bot rekomendasi manhwa**\n"
        "`!rekomendasi <judul>`: 5 rekomendasi (Cosine Similarity)\n"
        "`!euclidean <judul>`: 5 rekomendasi (Euclidean Distance)\n"
        "`!bandingkan <judul>`: bandingkan kedua metode\n"
        "Contoh: `!rekomendasi Solo Leveling`"
    )


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("Tulis judulnya juga, contoh: `!rekomendasi Solo Leveling`")
    elif isinstance(error, commands.CommandNotFound):
        return
    else:
        raise error


if __name__ == "__main__":
    token = baca_token()
    if not token:
        raise SystemExit("DISCORD_TOKEN belum diisi. Salin .env.example menjadi .env lalu isi token bot Anda.")
    bot.run(token)
