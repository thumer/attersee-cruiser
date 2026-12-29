using System.Runtime.InteropServices;
namespace AtterseeReal;
/// <summary>Materialtabelle des Spielkerns, ergaenzt um Klasse (feine Struktur im Shader) und nachgezogene Werte</summary>
public static class Stoffe
{
    // Klassen: 1 Lack, 2 Antirutsch, 3 Leder, 4 Gewebe, 5 Jeans, 6 Haut, 7 Haar, 8 Metall, 9 Gummi/Kunststoff, 10 Holz, 11 Teppich, 13 Stein, 14 Dach, 15 Putz, 16 Beton
    static int Klasse(string n)
    {
        bool H(params string[] t) => t.Any(n.Contains); if (n.StartsWith("e:")) { if (H("rumpf_schwarz", "gelcoat", "antifouling", "heck_acryl")) return 1; if (H("antirutsch")) return 2; if (H("leder_")) return 3; if (H("hemd", "stoff", "plane")) return 4; if (H("jeans")) return 5; if (H("haut", "kopf_")) return 6; if (H("haar", "bart", "brauen", "wimpern")) return 7; if (H("edelstahl", "alu", "schrift_silber")) return 8; if (H("gummi", "eva", "keder", "kunststoff", "fender", "buegel", "lenkrad", "radio_seite", "matte")) return 9; if (H("kork")) return 10; if (H("teppich")) return 11; return 0; }
        if (H("gasthaut")) return 20; if (H("gefieder")) return 21; if (H("schnabel", "schwan")) return 0; if (H("gastauge", "gastiris")) return 0; if (H("rost")) return 17; if (H("filz")) return 18; if (H("pvc_")) return 19; if (H("etikett", "papier", "geflecht", "rattan", "glasschrift", "schale_")) return 0; if (H("siebdruck", "kunststoff")) return 9; if (H("rumpf", "lack", "weiss", "schwan") && !H("gummi", "schirm")) return 1; if (H("plane", "segel", "schirm", "hemd", "hose", "banner")) return 4; if (H("haut")) return 6; if (H("haar")) return 7; if (H("stahl", "chrom", "alumin", "eisen")) return 8; if (H("gummi", "schlauch")) return 9; if (H("teak", "holz", "pfahl", "schindelwand")) return 10; if (H("stein", "quader", "kies", "backstein", "pflaster")) return 13; if (H("ziegel", "dach", "schindel")) return 14; if (H("putz")) return 15; if (H("beton")) return 16; return 0;
    }
    public static float[] Tabelle(ReadOnlySpan<byte> roh, List<string> namen)
    {
        var q = MemoryMarshal.Cast<byte, float>(roh); int n = q.Length / 16; var z = new float[n * 20];
        for (int i = 0; i < n; i++)
        {
            q.Slice(i * 16, 16).CopyTo(z.AsSpan(i * 20)); if (i >= namen.Count) continue; var s = z.AsSpan(i * 20, 20); var t = namen[i]; s[16] = Klasse(t); int k = (int)s[16];
            switch (t)
            {
                case "e:rumpf_schwarz": s[0] = .0035f; s[1] = .0045f; s[2] = .0085f; s[3] = .35f; s[5] = 1; s[6] = .035f; s[8] = 1; break; // tiefes Nachtblau unter Klarlack
                case "e:gelcoat_weiss": s[5] = 1; s[6] = .07f; s[3] = .45f; break;
                case "e:antirutsch": s[0] = .57f; s[1] = .545f; s[2] = .485f; break;
                case "e:leder_creme": case "e:leder_sitz": s[0] = .66f; s[1] = .625f; s[2] = .545f; s[7] = 0; break;
                case "e:lederhaut": s[3] = .30f; s[5] = 1; s[6] = .06f; break;
                case "e:iris": s[3] = .4f; s[5] = 1; s[6] = .04f; break;
                case "e:scheibe": s[15] = .42f; break;
                case "e:brille_glas": s[15] = .86f; break;
                case "e:lcd": s[11] = .06f; break;
            }
            if (t is "e:hemd_weiss" or "e:jeans" or "e:jeans_hell" or "f:hemd" or "f:hose") s[17] = 1; if (t is "e:kopf_gesicht" or "e:kopf_nacken") s[17] = 1;
            if (t.StartsWith("f:schirm_")) s[18] = t == "f:schirm_navy" ? .45f : .4f; if (t.StartsWith("f:segel_")) s[18] = .35f; if (t.StartsWith("f:flasche_") || t is "f:schwanauge" or "f:saft" or "f:gastauge" or "f:gastiris") { s[5] = 1; s[6] = .03f; }
            if (k == 1 && !t.StartsWith("e:")) { s[5] = 1; s[6] = .06f; s[3] = Math.Max(s[3], .4f); }
        }
        return z;
    }
}
