import asyncio, genshin

cookies = {"ltuid_v2": "486582703", "ltoken_v2": "v2_CAISDGM5b3FhcTNzM2d1OBokY2Q3NGJmNGYtMmUyOC00MDMwLWI1YzAtNzE4NmFmM2M1NWMzIN3nutgGKOTIzb4HMK_TgugBQgtiYnNfb3ZlcnNlYWoCU0c.3bMOawAAAAAB.MEUCIG7mFnOMVPZ2V-Vdkg7iL0pFj4-nty6rp17Ad2KVxvr9AiEA6aboGyVMB9Y3q5bvxbL5-IZmMg33B8pwHRp1pUwGpCg"}

async def main():
    client = genshin.Client(cookies, game=genshin.Game.ZZZ)
    agents = await client.get_zzz_agents()  # check the library docs for the current method name
    for a in agents:
        print("-", a.name, a.level, a)

asyncio.run(main())