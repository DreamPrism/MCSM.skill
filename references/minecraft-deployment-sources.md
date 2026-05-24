# Minecraft Deployment Sources

Use these sources when preparing a new modded Minecraft server for MCSManager. Prefer exact versions for reproducible deployments; use `latest`, `recommended`, or `stable` only when the user asked for automatic selection.

## Loader Server Jars

### Fabric

Primary source: Fabric Meta API.

- Minecraft versions: `https://meta.fabricmc.net/v2/versions/game`
- Loader versions for a Minecraft version: `https://meta.fabricmc.net/v2/versions/loader/{minecraft_version}`
- Installer versions: `https://meta.fabricmc.net/v2/versions/installer`
- Server profile JSON: `https://meta.fabricmc.net/v2/versions/loader/{minecraft_version}/{loader_version}/server/json`
- Server launcher jar: `https://meta.fabricmc.net/v2/versions/loader/{minecraft_version}/{loader_version}/{installer_version}/server/jar`

Example:

```bash
MC=1.21.11
LOADER=0.18.4
INSTALLER=1.1.1
curl -fL -o fabric-server-launch.jar \
  "https://meta.fabricmc.net/v2/versions/loader/${MC}/${LOADER}/${INSTALLER}/server/jar"
java -Xms1G -Xmx2G -jar fabric-server-launch.jar nogui
```

Notes:

- `loader_version` and `installer_version` may be `stable`, but resolving and pinning concrete versions is better for repeatable MCSM instances.
- `/server/jar` is the preferred automation path. Use the Fabric installer CLI only when old loader/installer constraints require it:

```bash
curl -fL -o fabric-installer.jar \
  "https://maven.fabricmc.net/net/fabricmc/fabric-installer/${INSTALLER}/fabric-installer-${INSTALLER}.jar"
java -jar fabric-installer.jar server -mcversion "$MC" -loader "$LOADER" -downloadMinecraft -dir .
```

### Forge

Primary sources: Forge promotions API and Forge Maven.

- Promotions API: `https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json`
- Maven metadata: `https://maven.minecraftforge.net/net/minecraftforge/forge/maven-metadata.xml`
- Installer jar pattern: `https://maven.minecraftforge.net/net/minecraftforge/forge/{mc_version}-{forge_version}/forge-{mc_version}-{forge_version}-installer.jar`

Example:

```bash
MC=1.20.1
FORGE=47.4.20
VER="${MC}-${FORGE}"
URL="https://maven.minecraftforge.net/net/minecraftforge/forge/${VER}/forge-${VER}-installer.jar"
curl -fL -o "forge-${VER}-installer.jar" "$URL"
curl -fL -o "forge-${VER}-installer.jar.sha256" "$URL.sha256"
sha256sum -c <(echo "$(cat forge-${VER}-installer.jar.sha256)  forge-${VER}-installer.jar")
java -jar "forge-${VER}-installer.jar" --installServer .
```

Use `promos["{mc_version}-recommended"]` when available, otherwise `promos["{mc_version}-latest"]`. Do not use Maven's global `<latest>` or `<release>` as the latest build for a specific Minecraft version.

### NeoForge

Primary source: NeoForge Maven.

- Maven metadata: `https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml`
- Installer jar pattern: `https://maven.neoforged.net/releases/net/neoforged/neoforge/{neo_version}/neoforge-{neo_version}-installer.jar`
- POM pattern: `https://maven.neoforged.net/releases/net/neoforged/neoforge/{neo_version}/neoforge-{neo_version}.pom`

Example:

```bash
NEO=21.1.200
URL="https://maven.neoforged.net/releases/net/neoforged/neoforge/${NEO}/neoforge-${NEO}-installer.jar"
curl -fL -o "neoforge-${NEO}-installer.jar" "$URL"
curl -fL -o "neoforge-${NEO}-installer.jar.sha256" "$URL.sha256"
sha256sum -c <(echo "$(cat neoforge-${NEO}-installer.jar.sha256)  neoforge-${NEO}-installer.jar")
java -jar "neoforge-${NEO}-installer.jar" --installServer .
```

NeoForge versions are not `{mc_version}-{loader_version}`. To map a NeoForge artifact to a Minecraft version, inspect the artifact POM/module and use the `net.neoforged:neoform` dependency version prefix, such as `1.21.1-...`.

## Loader Install And Launch Rules

- For Forge and NeoForge, install with `java -jar installer.jar --installServer .`.
- Prefer the generated `run.sh nogui` or `run.bat` as the MCSM launch command. Do not assume `java -jar forge-server.jar` or `java -jar neoforge-server.jar` will work on modern versions.
- Put JVM flags in `user_jvm_args.txt` when the installer generated that file.
- Handle `eula.txt` explicitly only when the user accepts the Minecraft EULA.
- Match Java to the Minecraft server version, not only the loader's minimum Java metadata. Recent Minecraft releases commonly require Java 21; older releases may require Java 17 or Java 8.

## Mod Sources

### Default: Modrinth

Use Modrinth as the default concentrated mod source because public read APIs are suitable for automation and return loader, game version, file hash, dependency, license, and client/server side metadata.

- Search: `GET https://api.modrinth.com/v2/search`
- Project: `GET https://api.modrinth.com/v2/project/{id_or_slug}`
- Versions: `GET https://api.modrinth.com/v2/project/{id_or_slug}/version?loaders=["fabric"]&game_versions=["1.20.1"]`

Recommended flow:

1. Search by slug/name with facets for `project_type:mod`, loader category, and Minecraft version.
2. Accept server deployments only when `server_side` is `required` or `optional`; warn or stop on `unsupported` or `unknown`.
3. Fetch project versions filtered by loader and game version.
4. Prefer `version_type=release`, then the primary file in `files[]`.
5. Download the file URL and verify `sha512` or `sha1`.
6. Recursively resolve `dependencies[]` where `dependency_type=required`.

Set a clear `User-Agent` for API calls. Respect Modrinth rate-limit headers and project licenses; do not build a public mirror or redistribute jars without checking license and platform rules.

### Optional: CurseForge

Use CurseForge only when the user provides an API key, such as `CURSEFORGE_API_KEY`. Do not store the key in the skill repository or print it in logs.

- Base URL: `https://api.curseforge.com`
- Header: `x-api-key: ...`
- Search mods: `GET /v1/mods/search?gameId={minecraft_game_id}&searchFilter={name}&gameVersion={mc_version}&modLoaderType={loader_type}`
- Files: `GET /v1/mods/{mod_id}/files?gameVersion={mc_version}&modLoaderType={loader_type}`
- Download URL: `GET /v1/mods/{mod_id}/files/{file_id}/download-url`

Common `modLoaderType` values: `1=Forge`, `4=Fabric`, `5=Quilt`, `6=NeoForge`.

Check `allowModDistribution` and file dependencies before downloading. CurseForge's API is useful as a fallback, but it has stricter API-key and caching terms and does not provide Modrinth-style server-side suitability for every mod.

## Sources To Avoid As Primary Automation Inputs

- Fabric, Forge, or NeoForge HTML download pages. They are for humans; use Meta API or Maven instead.
- Third-party mirrors, forum uploads, reposted GitHub releases, panel templates, Docker images, or cloud-disk links. They may be useful in emergencies but should not be the default trust root.
- Modrinth or CurseForge as the source for Fabric/Forge/NeoForge loader installers. They are mod/modpack sources, not authoritative loader installer sources.
