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
        unsafe_allow_html=True
    )

    # ==================================================
    # STATUS
    # ==================================================

    selected_status = st.selectbox(
        "Status",
        [
            "created",
            "completed"
        ]
    )

    # ==================================================
    # PROJECTEN
    # ==================================================

    try:

        projects = (
            supabase
            .table("new_app_quickscan")
            .select("*")
            .eq("status", selected_status)
            .order("naam")
            .execute()
        ).data

    except Exception as e:

        st.error(
            f"Fout bij ophalen projecten: {e}"
        )
        return

    if not projects:

        st.info(
            "Geen projecten gevonden."
        )
        return

    # ==================================================
    # PROJECT KIEZEN
    # ==================================================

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

    # ==================================================
    # PROJECTGEGEVENS
    # ==================================================

    st.subheader("Projectgegevens")

    naam = st.text_input(
        "Projectnaam",
        value=project.get("naam") or ""
    )

    opmerking = st.text_area(
        "Beschrijving",
        value=project.get("opmerking") or ""
    )

    opdrachtgever_naam = st.text_input(
        "Naam opdrachtgever",
        value=project.get("opdrachtgever_naam") or ""
    )

    opdrachtgever_telefoon = st.text_input(
        "Telefoonnummer",
        value=project.get("opdrachtgever_telefoon") or ""
    )

    opdrachtgever_email = st.text_input(
        "E-mail",
        value=project.get("opdrachtgever_email") or ""
    )

    # ==================================================
    # CREATED PROJECT
    # ==================================================

    if selected_status == "created":

        datum = None
        veldwerker = None
        starttijd = None
        eindtijd = None
        temperatuur = None
        windsnelheid = None
        regen = None
        eindopmerking = None

    # ==================================================
    # COMPLETED PROJECT
    # ==================================================

    else:

        st.divider()

        st.subheader("Veldgegevens")

        datum = st.text_input(
            "Datum",
            value=str(
                project.get("datum") or ""
            )
        )

        veldwerker = st.text_input(
            "Veldwerker",
            value=project.get("veldwerker") or ""
        )

        starttijd = st.text_input(
            "Starttijd",
            value=project.get("starttijd") or ""
        )

        eindtijd = st.text_input(
            "Eindtijd",
            value=project.get("eindtijd") or ""
        )

        temperatuur = st.number_input(
            "Temperatuur (°C)",
            value=float(
                project.get("temperatuur") or 0
            ),
            step=0.1
        )

        windsnelheid = st.text_input(
            "Windsnelheid",
            value=project.get("windsnelheid") or ""
        )

        regen = st.text_input(
            "Regen",
            value=project.get("regen") or ""
        )

        st.divider()

        st.subheader("Eindopmerking")

        eindopmerking = st.text_area(
            "",
            value=project.get("eindopmerking") or "",
            height=200
        )

        # ================================================
        # FOTO'S
        # ================================================

        st.divider()

        st.subheader("Foto's")

        try:

            fotos = (
                supabase
                .table("new_app_quickscan_fotos")
                .select("*")
                .eq(
                    "quickscan_id",
                    project_id
                )
                .order(
                    "aangemaakt_op"
                )
                .execute()
            )

            if not fotos.data:

                st.info(
                    "Geen foto's gevonden."
                )

            else:

                for foto in fotos.data:

                    try:

                        image_bytes = (
                            supabase.storage
                            .from_("new_app")
                            .download(
                                foto["foto_pad"]
                            )
                        )

                        st.image(
                            image_bytes,
                            use_container_width=True
                        )

                        st.write(
                            f"**Beschrijving:** {foto.get('beschrijving') or '-'}"
                        )

                        st.write(
                            f"**Soortgroep:** {foto.get('soortgroep') or '-'}"
                        )

                        st.divider()

                    except Exception as foto_error:

                        st.warning(
                            f"Foto kon niet worden geladen: {foto_error}"
                        )

        except Exception as e:

            st.warning(
                f"Foto's konden niet worden opgehaald: {e}"
            )

    # ==================================================
    # GEOJSON
    # ==================================================

    st.divider()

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

    st.subheader("Projectgebied")

    edited_geojson = draw_geometry_with_existing(
        current_geojson,
        key=f"edit_map_{project_id}"
    )

    # ==================================================
    # OPSLAAN
    # ==================================================

    st.divider()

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

            # geometry opslaan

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

            update_data = {

                "naam": naam,
                "opmerking": opmerking,

                "opdrachtgever_naam":
                    opdrachtgever_naam,

                "opdrachtgever_telefoon":
                    opdrachtgever_telefoon,

                "opdrachtgever_email":
                    opdrachtgever_email

            }

            if selected_status == "completed":

                update_data.update({

                    "datum": datum,
                    "veldwerker": veldwerker,
                    "starttijd": starttijd,
                    "eindtijd": eindtijd,
                    "temperatuur": temperatuur,
                    "windsnelheid": windsnelheid,
                    "regen": regen,
                    "eindopmerking": eindopmerking

                })

            (
                supabase
                .table("new_app_quickscan")
                .update(update_data)
                .eq("id", project_id)
                .execute()
            )

            st.success(
                "✅ Project succesvol bijgewerkt."
            )

        except Exception as e:

            st.error(
                f"Opslaan mislukt: {e}"
            )
