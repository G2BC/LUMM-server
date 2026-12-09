"""Species export in the public snapshot format.

Shared by ``scripts/snapshot_db.py`` (JSON/XLSX snapshot) and the authenticated
``GET /species/dashboard`` route, so both produce the same rows.
"""

from datetime import UTC, datetime

from app.models.species import Species
from app.models.species_characteristics import SpeciesCharacteristics
from sqlalchemy.orm import joinedload, selectinload

# Version of the dashboard payload format (not a data version).
DASHBOARD_PAYLOAD_VERSION = 1


def _id(value) -> str | None:
    """Convert numeric IDs to str, keeping None."""
    return str(value) if value is not None else None


class SpeciesExportService:
    @staticmethod
    def query_species(only_visible: bool = False) -> list[Species]:
        """Load every species with the relations used by the row builders, ordered by id.

        Args:
            only_visible: When true, return only species with ``is_visible = true``.
        """
        query = Species.query.options(
            joinedload(Species.taxonomy),
            joinedload(Species.characteristics).selectinload(SpeciesCharacteristics.habitats),
            joinedload(Species.characteristics).selectinload(SpeciesCharacteristics.growth_forms),
            joinedload(Species.characteristics).selectinload(SpeciesCharacteristics.substrates),
            joinedload(Species.characteristics).selectinload(
                SpeciesCharacteristics.nutrition_modes
            ),
            selectinload(Species.distributions),
            selectinload(Species.similar_species_links),
        )
        if only_visible:
            query = query.filter(Species.is_visible.is_(True))
        return query.order_by(Species.id).all()

    @staticmethod
    def build_row_pt(s) -> dict:
        """Build one species row with Portuguese keys (snapshot format)."""
        t = s.taxonomy
        c = s.characteristics
        return {
            "LUMM_ID": s.id,
            "Nome científico": s.scientific_name,
            "Linhagem": s.lineage,
            "Família": s.family,
            "Grupo": s.group_name,
            "Seção": s.section,
            "País do espécime tipo": s.type_country,
            "MycoBank #": _id(s.mycobank_index_fungorum_id),
            "Tipo Mycobank": s.mycobank_type,
            "NCBI Taxonomy ID": _id(s.ncbi_taxonomy_id),
            "iNaturalist Taxon ID": _id(s.inaturalist_taxon_id),
            "IUCN Redlist ID": s.iucn_redlist,
            "Unite Taxon ID": _id(s.unite_taxon_id),
            "Taxonomia": {
                "Classificação": t.classification if t else None,
                "Sinônimos": t.synonyms if t else None,
                "Tipo do nome": t.name_type if t else None,
                "Gênero": t.gender if t else None,
                "Ano da publicação": t.years_of_effective_publication if t else None,
                "Autores": t.authors if t else None,
            },
            "Características": {
                "Anatomia bioluminescente": {
                    "Micélio": c.lum_mycelium if c else None,
                    "Basidioma": c.lum_basidiome if c else None,
                    "Estipe (Caule)": c.lum_stipe if c else None,
                    "Píleo (Chapéu)": c.lum_pileus if c else None,
                    "Lamelas": c.lum_lamellae if c else None,
                    "Esporos": c.lum_spores if c else None,
                },
                "Biomas": [h.label_pt for h in c.habitats] if c else [],
                "Forma de crescimento": [g.label_pt for g in c.growth_forms] if c else [],
                "Substrato": [sub.label_pt for sub in c.substrates] if c else [],
                "Estilo de vida": [n.label_pt for n in c.nutrition_modes] if c else [],
                "Status de conservação": c.conservation_status if c else None,
                "Ano da avaliação IUCN": c.iucn_assessment_year if c else None,
                "Link da avaliação IUCN": c.iucn_assessment_url if c else None,
                "Comestível": c.edible if c else None,
                "Cultivo possível": c.cultivation_possible if c else None,
                "Cultivo": c.cultivation_pt if c else None,
                "Dicas para encontrar": c.finding_tips_pt if c else None,
                "Espécies vegetais associadas": c.nearby_trees_pt if c else None,
                "Curiosidades": c.curiosities_pt if c else None,
                "Descrição geral": c.general_description_pt if c else None,
                "Cores": c.colors_pt if c else None,
                "Altura média do basidioma (cm)": c.size_cm if c else None,
                "Estação de frutificação (Início)": c.season_start_month if c else None,
                "Estação de frutificação (Fim)": c.season_end_month if c else None,
                "Regiões biogeográficas de ocorrência": [
                    f"({d.slug}) {d.label_pt}" for d in s.distributions
                ],
                "Espécies similares (LUMM_ID)": [
                    _id(link.similar_species_id) for link in s.similar_species_links
                ],
            },
        }

    @staticmethod
    def build_row_en(s) -> dict:
        """Build one species row with English keys (snapshot format)."""
        t = s.taxonomy
        c = s.characteristics
        return {
            "LUMM_ID": s.id,
            "Scientific name": s.scientific_name,
            "Lineage": s.lineage,
            "Family": s.family,
            "Group": s.group_name,
            "Section": s.section,
            "Type specimen country": s.type_country,
            "MycoBank #": _id(s.mycobank_index_fungorum_id),
            "MycoBank type": s.mycobank_type,
            "NCBI Taxonomy ID": _id(s.ncbi_taxonomy_id),
            "iNaturalist Taxon ID": _id(s.inaturalist_taxon_id),
            "IUCN Redlist ID": s.iucn_redlist,
            "Unite Taxon ID": _id(s.unite_taxon_id),
            "Taxonomy": {
                "Classification": t.classification if t else None,
                "Synonyms": t.synonyms if t else None,
                "Name type": t.name_type if t else None,
                "Gender": t.gender if t else None,
                "Year of publication": t.years_of_effective_publication if t else None,
                "Authors": t.authors if t else None,
            },
            "Characteristics": {
                "Bioluminescent anatomy": {
                    "Mycelium": c.lum_mycelium if c else None,
                    "Basidiome": c.lum_basidiome if c else None,
                    "Stipe (Stem)": c.lum_stipe if c else None,
                    "Pileus (Cap)": c.lum_pileus if c else None,
                    "Lamellae": c.lum_lamellae if c else None,
                    "Spores": c.lum_spores if c else None,
                },
                "Biomes": [h.label_en for h in c.habitats] if c else [],
                "Growth form": [g.label_en for g in c.growth_forms] if c else [],
                "Substrate": [sub.label_en for sub in c.substrates] if c else [],
                "Lifestyle": [n.label_en for n in c.nutrition_modes] if c else [],
                "Conservation status": c.conservation_status if c else None,
                "IUCN assessment year": c.iucn_assessment_year if c else None,
                "IUCN assessment link": c.iucn_assessment_url if c else None,
                "Edible": c.edible if c else None,
                "Cultivation possible": c.cultivation_possible if c else None,
                "Cultivation": c.cultivation if c else None,
                "Finding tips": c.finding_tips if c else None,
                "Associated plant species": c.nearby_trees if c else None,
                "Curiosities": c.curiosities if c else None,
                "General description": c.general_description if c else None,
                "Colors": c.colors if c else None,
                "Mean basidiome height (cm)": c.size_cm if c else None,
                "Fruiting season start": c.season_start_month if c else None,
                "Fruiting season end": c.season_end_month if c else None,
                "Biogeographic regions of occurrence": [
                    f"({d.slug}) {d.label_en}" for d in s.distributions
                ],
                "Similar species (LUMM_ID)": [
                    _id(link.similar_species_id) for link in s.similar_species_links
                ],
            },
        }

    @classmethod
    def build_dashboard_payload(cls, lang: str) -> dict:
        """Build the dashboard payload from the current database (visible species only).

        Same top-level shape as the JSON snapshot. ``lang`` must be "pt" or "en"
        (validated by the route).
        """
        species = cls.query_species(only_visible=True)
        builder = cls.build_row_pt if lang == "pt" else cls.build_row_en
        data = [builder(s) for s in species]
        return {
            "version": DASHBOARD_PAYLOAD_VERSION,
            "lang": lang,
            "generated_at": datetime.now(UTC).isoformat(),
            "total_records": len(data),
            "data": data,
        }
