import json

import streamlit as st

from utils.supabase_client import supabase
from utils.geometry_tools import draw_geometry_with_existing


def edit_quickscan_page():

    st.markdown(
        """
        <h1 style="text-align:center;">
        Quickscan Bewerken
        </h1>

        <hr style="border:2px solid #0078D4;">
        """,
        unsafe_allow_html=True,
    )

    # ==============================================
    # STATUS SELECTIE
    # ==============================================

    selected_status = st.selectbox(
        "Status",
        [
            "created",
            "completed"
        ]
    )

    # ==============================================
    # PROJECTEN OPHALEN
    # ==============================================

    try:

        resp = (
            supabase
            .table("new_app_quickscan")
            .select("*")
            .eq("status", selected_status)
            .order("naam")
            .execute()
        )

        projects = resp.data

    except Exception as e:

        st.error(
            f"Fout bij ophalen projecten: {e}"
        )
        return

    if not projects:

        st.info(
            f"Geen projecten gevonden met status '{selected_status}'."
        )

        return

    # ==============================================
    # PROJECT SELECTIE
    # ==============================================

    selected_project_name = st.selectbox(
        "Project",
        [p["naam"] for p in projects]
    )

    project = next(
        p for p in projects
        if p["naam"] == selected_project_name
    )

    project_id = project["id"]

    st.divider()

    # ==============================================
    # BASISGEGEVENS BEWERKEN
    # ==============================================
    
    st.subheader("Projectgegevens")
    
    naam = st.text_input(
        "Projectnaam",
        value=project.get("naam", "")
    )
    
    opmerking = st.text_area(
        "Beschrijving",
        value=project.get("opmerking", "")
    )
    
    status = st.selectbox(
        "Status",
        [
            "created",
            "completed"
        ],
        index=(
            ["created", "completed"].index(
                project.get("status", "created")
            )
        )
    )

    st.subheader("Opdrachtgever")
    
    opdrachtgever_naam = st.text_input(
        "Naam opdrachtgever",
        value=project.get(
            "opdrachtgever_naam",
            ""
        )
    )
    
    opdrachtgever_tel = st.text_input(
        "Telefoonnummer",
        value=project.get(
            "opdrachtgever_telefoon",
            ""
        )
    )
    
    opdrachtgever_email = st.text_input(
        "E-mail",
        value=project.get(
            "opdrachtgever_email",
            ""
        )
    )

    st.subheader("Veldbezoek")
    
    datum = st.text_input(
        "Datum",
        value=str(
            project.get(
                "datum",
                ""
            ) or ""
        )
    )
    
    veldwerker = st.text_input(
        "Veldwerker",
        value=project.get(
            "veldwerker",
            ""
        )
    )
    
    starttijd = st.text_input(
        "Starttijd",
        value=project.get(
            "starttijd",
            ""
        )
    )
    
    eindtijd = st.text_input(
        "Eindtijd",
        value=project.get(
            "eindtijd",
            ""
        )
    )
    
    temperatuur = st.number_input(
        "Temperatuur",
        value=float(
            project.get(
                "temperatuur",
                0
            ) or 0
        )
    )
    
    windsnelheid = st.text_input(
        "Windsnelheid",
        value=project.get(
            "windsnelheid",
            ""
        )
    )
    
    regen = st.text_input(
        "Regen",
        value=project.get(
            "regen",
            ""
        )
    )

    st.subheader("Eindopmerking")
    
    eindopmerking = st.text_area(
        "Eindopmerking",
        value=project.get(
            "eindopmerking",
            ""
        )
    )


    # ==============================================
    # PROJECT INFO
    # ==============================================

    st.subheader(project["naam"])

    col1, col2 = st.columns(2)

    with col1:

        st.write(
            f"**Status:** {project.get('status', '-')}"
        )

        st.write(
            f"**Aangemaakt:** {project.get('created_at', '-')}"
        )

    with col2:

        st.write(
            f"**Veldwerker:** {project.get('veldwerker', '-')}"
        )

        st.write(
            f"**Datum:** {project.get('datum', '-')}"
        )

    st.divider()

    # ==============================================
    # GEOJSON LADEN
    # ==============================================

    try:

        geometry_path = (
            f"quickscan/geometries/{project_id}.geojson"
        )

        geometry_bytes = (
            supabase.storage
            .from_("new_app")
            .download(
                geometry_path
            )
        )

        current_geojson = json.loads(
            geometry_bytes.decode("utf-8")
        )

    except Exception as e:

        st.error(
            f"GeoJSON laden mislukt: {e}"
        )

        return

    # ==============================================
    # GEOMETRIE TONEN / BEWERKEN
    # ==============================================

    st.subheader("Projectgebied")

    edited_geojson = draw_geometry_with_existing(
        current_geojson,
        key=f"edit_map_{project_id}"
    )

    st.divider()

    # ==============================================
    # GEOMETRIE OPSLAAN
    # ==============================================

    if st.button(
        "💾 Alles opslaan",
        use_container_width=True,
        type="primary"
    ):

        try:

            geojson_to_save = (
                edited_geojson
                if edited_geojson
                else current_geojson
            )

            supabase.storage \
                .from_("new_app") \
                .upload(
                    geometry_path,
                    json.dumps(
                        geojson_to_save
                    ).encode("utf-8"),
                    file_options={
                        "content-type":
                        "application/geo+json",
                        "x-upsert": "true"
                    }
                )

            supabase.table(
                "new_app_quickscan"
            ).update(
                {
                    "naam": naam,
                    "opmerking": opmerking,
                    "opdrachtgever_naam": opdrachtgever_naam,
                    "opdrachtgever_telefoon": opdrachtgever_tel,
                    "opdrachtgever_email": opdrachtgever_email,
                    "datum": datum,
                    "veldwerker": veldwerker,
                    "starttijd": starttijd,
                    "eindtijd": eindtijd,
                    "temperatuur": temperatuur,
                    "windsnelheid": windsnelheid,
                    "regen": regen,
                    "status": status,
                    "eindopmerking": eindopmerking
                }
            ).eq(
                "id",
                project_id
            ).execute()

            st.success(
                "✅ Project bijgewerkt."
            )


        except Exception as e:

            st.error(
                f"Opslaan mislukt: {e}"
            )
