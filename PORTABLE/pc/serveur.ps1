# Sert le dossier du jeu au navigateur de ce PC seulement (localhost), puis ouvre la page. Fermer la fenêtre arrête tout.
$dossier = Join-Path $PSScriptRoot 'web'
$types = @{ '.html' = 'text/html; charset=utf-8'; '.js' = 'text/javascript; charset=utf-8'; '.wasm' = 'application/wasm'; '.json' = 'application/json'; '.jpg' = 'image/jpeg'; '.png' = 'image/png'; '.woff2' = 'font/woff2' }
# toujours le même port si possible : les sauvegardes du navigateur sont rangées par adresse
$http = $null
foreach ($port in 8377, 8378, 8379, 18377) {
	$h = New-Object System.Net.HttpListener
	$h.Prefixes.Add("http://localhost:$port/")
	try { $h.Start(); $http = $h; break } catch { }
}
if (-not $http) { Write-Host 'Impossible de demarrer : les ports 8377 a 8379 sont occupes.'; Read-Host 'Entree pour fermer'; exit 1 }
Write-Host "MAKILA est ouvert dans le navigateur : http://localhost:$port/"
Write-Host 'Gardez cette fenetre ouverte pendant la partie.'
if (-not $env:MAKILA_SANS_NAVIGATEUR) { Start-Process "http://localhost:$port/" }
while ($http.IsListening) {
	$c = $http.GetContext()
	$r = $c.Response
	try {
		$nom = [Uri]::UnescapeDataString($c.Request.Url.AbsolutePath).TrimStart('/')
		if ($nom -eq '') { $nom = 'index.html' }
		$f = Join-Path $dossier $nom
		if ($nom.Contains('..') -or -not (Test-Path -LiteralPath $f -PathType Leaf)) { $r.StatusCode = 404 }
		else {
			$t = $types[[IO.Path]::GetExtension($f).ToLower()]
			if (-not $t) { $t = 'application/octet-stream' }
			$b = [IO.File]::ReadAllBytes($f)
			$r.ContentType = $t
			$r.ContentLength64 = $b.Length
			$r.OutputStream.Write($b, 0, $b.Length)
		}
	} catch { }
	try { $r.Close() } catch { }
}
