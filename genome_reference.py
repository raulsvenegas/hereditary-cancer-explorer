
"""Step 106: MySQL access layer for Ensembl genomic references."""

from collections import defaultdict


def list_genes(query):

    rows = query("""
        SELECT gene_symbol
        FROM ensembl_genes
        ORDER BY gene_symbol
    """)

    return [row["gene_symbol"] for row in rows]


def load_reference(symbol, query):

    symbol = symbol.strip().upper()

    # ==========================================
    # 1. GENE REFERENCE AND SOURCE METADATA
    # ==========================================

    genes = query("""
        SELECT *
        FROM ensembl_genes
        WHERE gene_symbol = %s
    """, (symbol,))

    if not genes:
        raise LookupError(
            f"Gene not available: {symbol}"
        )

    g = genes[0]

    if (
        g["assembly"] != "GRCh38"
        or g["coordinate_system"] != "1-based inclusive"
    ):
        raise ValueError("Invalid reference system")

    gene_id = g["gene_id"]

    gene = {
        "id": gene_id,
        "version": g["gene_version"],
        "display_name": g["gene_symbol"],
        "assembly_name": g["assembly"],
        "seq_region_name": g["chromosome"],
        "start": g["genomic_start"],
        "end": g["genomic_end"],
        "strand": g["strand"],
        "biotype": g["biotype"],
        "description": g["description"],
        "canonical_transcript": g["canonical_transcript"],
        "Transcript": []
    }

    # ==========================================
    # 2. TRANSCRIPTS AND TRANSLATIONS
    # ==========================================

    transcript_rows = query("""
        SELECT *
        FROM ensembl_transcripts
        WHERE gene_id = %s
        ORDER BY is_canonical DESC, transcript_id
    """, (gene_id,))

    # ==========================================
    # 3. EXON FEATURES AND TRANSCRIPT EXON LINKS
    # ==========================================

    exon_rows = query("""
        SELECT
            te.transcript_id,
            te.exon_rank,
            e.exon_id,
            e.exon_version,
            e.assembly,
            e.chromosome,
            e.genomic_start,
            e.genomic_end,
            e.strand

        FROM ensembl_transcript_exons AS te

        INNER JOIN ensembl_exons AS e
            ON te.exon_key = e.exon_key

        INNER JOIN ensembl_transcripts AS t
            ON te.transcript_id = t.transcript_id

        WHERE t.gene_id = %s

        ORDER BY te.transcript_id, te.exon_rank

    """, (gene_id,))

    exons_by_transcript = defaultdict(list)

    for e in exon_rows:

        exon = {
            "id": e["exon_id"],
            "version": e["exon_version"],
            "assembly_name": e["assembly"],
            "seq_region_name": e["chromosome"],
            "start": e["genomic_start"],
            "end": e["genomic_end"],
            "strand": e["strand"],
            "rank": e["exon_rank"]
        }

        exons_by_transcript[
            e["transcript_id"]
        ].append(exon)

    # ==========================================
    # 4. RECONSTRUCT TRANSCRIPT STRUCTURES
    # ==========================================

    for t in transcript_rows:

        transcript_id = t["transcript_id"]

        transcript = {
            "id": transcript_id,
            "version": t["transcript_version"],
            "Parent": gene_id,
            "display_name": t["display_name"],
            "assembly_name": g["assembly"],
            "seq_region_name": t["chromosome"],
            "start": t["genomic_start"],
            "end": t["genomic_end"],
            "strand": t["strand"],
            "biotype": t["biotype"],
            "length": t["transcript_length"],
            "is_canonical": t["is_canonical"],
            "Exon": exons_by_transcript[transcript_id]
        }

        if t["translation_id"] is not None:

            transcript["Translation"] = {
                "id": t["translation_id"],
                "version": t["translation_version"],
                "Parent": transcript_id,
                "start": t["translation_start_raw"],
                "end": t["translation_end_raw"],
                "length": t["protein_length"]
            }

        if not transcript["Exon"]:
            raise ValueError(
                f"Transcript without exons: {transcript_id}"
            )

        gene["Transcript"].append(transcript)

    if not gene["Transcript"]:
        raise ValueError(
            f"Gene without transcripts: {symbol}"
        )

    # ==========================================
    # 5. REFERENCE PROVENANCE
    # ==========================================

    reference = {
        "gene_symbol": g["gene_symbol"],
        "source": g["source"],
        "source_url": g["source_url"],
        "retrieved_at": g["retrieved_at"],
        "response_sha256": g["response_sha256"],
        "assembly": g["assembly"],
        "coordinate_system": g["coordinate_system"],
        "validation_status": g["validation_status"],
        "storage": "MySQL",
        "gene": gene
    }

    return reference, gene


# ==========================================
# 6. READ-ONLY INTEGRATION TEST
# ==========================================

def main():

    from getpass import getpass
    from db import get_connection

    password = getpass("MySQL password: ")

    connection = get_connection(password)
    cursor = connection.cursor(dictionary=True)

    def query(sql, params=()):

        cursor.execute(sql, params)

        return cursor.fetchall()

    try:

        print("\n--- GENOME REFERENCE TEST ---")

        symbols = list_genes(query)

        print("Available genes:", len(symbols))

        transcript_count = 0
        coding_count = 0
        translation_count = 0
        exon_link_count = 0
        canonical_count = 0

        test_genes = (
            "RECQL4",
            "BRCA1",
            "BRCA2",
            "TP53"
        )

        for symbol in symbols:

            reference, gene = load_reference(
                symbol, query
            )

            transcripts = gene["Transcript"]

            transcript_count += len(transcripts)

            coding_count += sum(
                t["biotype"] == "protein_coding"
                for t in transcripts
            )

            translation_count += sum(
                bool(t.get("Translation"))
                for t in transcripts
            )

            exon_link_count += sum(
                len(t["Exon"])
                for t in transcripts
            )

            canonical = [
                t for t in transcripts
                if t["is_canonical"] == 1
            ]

            if len(canonical) != 1:
                raise ValueError(
                    f"Invalid canonical transcript: {symbol}"
                )

            canonical_count += 1

            if symbol in test_genes:

                t = canonical[0]

                print(f"\n--- {symbol} ---")
                print("Gene ID:", gene["id"])
                print("Chromosome:", gene["seq_region_name"])
                print("Strand:", gene["strand"])
                print("Transcripts:", len(transcripts))

                print(
                    "Canonical transcript:",
                    f'{t["id"]}.{t["version"]}'
                )

                print(
                    "Canonical exons:",
                    len(t["Exon"])
                )

                print("Storage:", reference["storage"])

        print("\n--- GLOBAL VALIDATION ---")
        print("Genes:", len(symbols))
        print("Transcripts:", transcript_count)
        print("Protein coding:", coding_count)
        print("Translations:", translation_count)
        print("Transcript exon links:", exon_link_count)
        print("Canonical transcripts:", canonical_count)

        actual = (
            len(symbols),
            transcript_count,
            coding_count,
            translation_count,
            exon_link_count,
            canonical_count
        )

        expected = (
            68,
            2849,
            1610,
            2363,
            40284,
            68
        )

        if actual != expected:
            raise ValueError(
                f"Count mismatch: {actual}"
            )

        print("\nGENOME REFERENCE VALIDATION: PASS")

    finally:

        cursor.close()
        connection.close()

        print("No database records modified.")


if __name__ == "__main__":

    main()
