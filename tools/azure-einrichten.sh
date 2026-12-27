#!/bin/bash
# Einmalig: Azure Static Web App, Deployer-Konto (OpenID Connect, ohne Passwort) und GitHub-Secrets anlegen. Mehrfach ausfuehrbar.
# Vorher: az login --tenant <tenant>  und  gh auth login.   Aufruf: SUB=<abo-id> bash tools/azure-einrichten.sh
set -euo pipefail
export MSYS_NO_PATHCONV=1      # Git Bash soll /subscriptions/... nicht umschreiben
: "${SUB:?SUB=<abo-id> fehlt}"; RG=${RG:-rg-attersee-cruiser}; APP=${APP:-attersee-cruiser}; ORT=${ORT:-westeurope}; REPO=${REPO:-thumer/attersee-cruiser}; NAME=deployer-attersee-cruiser
type az >/dev/null 2>&1 || az() { "${AZ_PY:?az nicht gefunden}" -m azure.cli "$@"; }
type gh >/dev/null 2>&1 || gh() { "${GH:?gh nicht gefunden}" "$@"; }
s() { tr -d '\r'; }
az account set --subscription "$SUB"; TEN=$(az account show --query tenantId -o tsv | s)
az group show -n "$RG" --query "{Gruppe:name, Ort:location}" -o tsv
az staticwebapp show -n "$APP" -g "$RG" -o none 2>/dev/null || az staticwebapp create -n "$APP" -g "$RG" -l "$ORT" --sku Free -o none
ID=$(az staticwebapp show -n "$APP" -g "$RG" --query id -o tsv | s); HOST=$(az staticwebapp show -n "$APP" -g "$RG" --query defaultHostname -o tsv | s)
CID=$(az ad app list --display-name "$NAME" --query "[0].appId" -o tsv | s); [ -n "$CID" ] || CID=$(az ad app create --display-name "$NAME" --query appId -o tsv | s)
az ad sp show --id "$CID" -o none 2>/dev/null || { az ad sp create --id "$CID" -o none; sleep 20; }
# Vertrauen nur fuer die Umgebung "production" dieses einen Repositorys
# GitHub liefert bei neuen Repositorys einen Namen mit festen Nummern (repo:name@id/repo@id), darum dort nachfragen
VOR=$(gh api "repos/$REPO/actions/oidc/customization/sub" --jq '.sub_claim_prefix // empty' 2>/dev/null | s || true); SUBJ="${VOR:-repo:$REPO}:environment:production"
IST=$(az ad app federated-credential list --id "$CID" --query "[?name=='github-production'].subject" -o tsv | s)
if [ "$IST" != "$SUBJ" ]; then
  T=$(mktemp); echo "{\"name\":\"github-production\",\"issuer\":\"https://token.actions.githubusercontent.com\",\"subject\":\"$SUBJ\",\"audiences\":[\"api://AzureADTokenExchange\"]}" > "$T"
  F=$T; command -v cygpath >/dev/null && F=$(cygpath -m "$T")
  if [ -z "$IST" ]; then az ad app federated-credential create --id "$CID" --parameters "$F" -o none; else az ad app federated-credential update --id "$CID" --federated-credential-id github-production --parameters "$F" -o none; fi; rm "$T"
fi
# Rechte nur auf diese eine Web-App, nicht auf Gruppe oder Abo
SP=$(az ad sp show --id "$CID" --query id -o tsv | s)
[ -n "$(az role assignment list --assignee "$SP" --scope "$ID" --query "[0].id" -o tsv | s)" ] || az role assignment create --assignee-object-id "$SP" --assignee-principal-type ServicePrincipal --role Contributor --scope "$ID" -o none
printf %s "$CID" | gh secret set AZURE_CLIENT_ID -R "$REPO"; printf %s "$TEN" | gh secret set AZURE_TENANT_ID -R "$REPO"; printf %s "$SUB" | gh secret set AZURE_SUBSCRIPTION_ID -R "$REPO"
echo "Fertig: https://$HOST"
