# Despliegue en Coolify - Menti2026

Guía para instalar la aplicación en [Coolify](https://coolify.io) con SQLite persistente.

## Requisitos

- Servidor con Coolify instalado
- Repositorio Git con este proyecto (GitHub, GitLab, etc.)
- Dominio opcional (Coolify puede generar uno automáticamente)

## Opción A: Dockerfile (recomendada)

### 1. Crear recurso en Coolify

1. **+ Add** → **Application**
2. Conecta tu repositorio Git
3. **Build Pack:** selecciona **Dockerfile**
4. **Puerto expuesto:** `8000`

### 2. Variables de entorno

En la pestaña **Environment Variables** del recurso:

| Variable | Valor | Obligatoria |
|----------|-------|-------------|
| `PORT` | `8000` | Sí |
| `SECRET_KEY` | Cadena aleatoria larga | Sí |
| `ADMIN_USERNAME` | Tu usuario admin | Sí |
| `ADMIN_PASSWORD` | Contraseña segura | Sí |
| `DATABASE_URL` | `sqlite:////app/instance/menti2026.db` | Recomendada |

### 3. Almacenamiento persistente (importante)

Sin esto, la base de datos se borra en cada redeploy.

1. Ve a la pestaña **Storages** (o **Persistent Storage**)
2. Agrega un **Volume Mount**:
   - **Name:** `menti-data` (o el nombre que prefieras)
   - **Destination Path:** `/app/instance`

Coolify crea el volumen automáticamente y lo monta en esa ruta.

### 4. Desplegar

1. Haz clic en **Deploy**
2. Espera a que el build termine
3. Abre la URL generada por Coolify

**Panel admin:** `https://tu-dominio/admin/login`

### 5. Dominio y HTTPS (puerto 443)

No cambies `PORT` a 443 en el código ni en las variables de entorno. La app sigue en **8000** dentro del contenedor; Coolify publica en **443** con HTTPS mediante su proxy.

1. En **Domains / FQDNs**, agrega tu dominio (ej. `menti.tudominio.com`)
2. Activa **SSL** con Let's Encrypt (o sube tu certificado)
3. Opcional: activa **Force HTTPS** para redirigir HTTP → HTTPS
4. En tu DNS, apunta un registro **A** o **CNAME** al servidor de Coolify

```
Internet → https://tu-dominio:443 → Proxy Coolify (SSL) → Contenedor :8000
```

---

## Opción B: Docker Compose

Si prefieres que el volumen ya venga definido en el repositorio:

1. **+ Add** → **Application**
2. Conecta el repositorio
3. **Build Pack:** selecciona **Docker Compose**
4. Archivo: `docker-compose.yml`
5. Configura las mismas variables de entorno (`SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`)
6. **Puerto expuesto:** `8000`
7. **Deploy**

> Con Docker Compose el volumen `menti_instance` ya está declarado. No necesitas configurar Storages manualmente, salvo que quieras un bind mount al host.
>
> **Importante:** no agregues `ports:` en `docker-compose.yml`. Coolify enruta el tráfico con su proxy interno; publicar el puerto 8000 en el host provoca el error `port is already allocated`.

---

## Verificación post-despliegue

1. La página principal (`/`) carga correctamente
2. Puedes iniciar sesión en `/admin/login`
3. Creas una encuesta y, tras redeployar, los datos siguen ahí (confirma que el volumen funciona)

---

## Notas de producción

- **Un solo worker:** Gunicorn usa `--workers 1` porque SQLite no soporta bien escrituras concurrentes desde múltiples procesos.
- **Backups:** Copia periódicamente el archivo `menti2026.db` del volumen montado en `/app/instance`.
- **Preview deployments:** Si activas previews de PR, usa un volumen separado o desactiva previews para evitar conflictos con la BD compartida.
- **Migrar a Postgres:** Cambia `DATABASE_URL` a una URI de PostgreSQL (Coolify puede desplegar Postgres como servicio aparte) sin modificar el código.

---

## Probar el contenedor localmente (antes de subir)

```powershell
cd "ruta\al\proyecto\menti2026"
docker compose -f docker-compose.yml -f docker-compose.local.yml up --build
```

Abre http://localhost:8000
