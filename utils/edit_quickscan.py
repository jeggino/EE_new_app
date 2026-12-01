import json
import streamlit as st

from utils.supabase_client import supabase
from utils.geometry_tools import draw_geometry_with_existing
from utils.species_groups import SPECIES_GROUPS

from utils.gis_natura2000 import (
    voer_gis_analyse_natura2000_edit
)

from utils.gis_nnn import (
    voer_gis_analyse_nnn_edit
)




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
    # GEOJSON
    # ==================================================

    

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
    # NATURA and NNN recalculation
    # ==================================================

    geometry_changed = (
        edited_geojson is not None
        and edited_geojson != current_geojson
    )
    
    if geometry_changed:
    
        st.warning(
            "De geometrie is aangepast. Sla eerst het project op en bereken daarna Natura2000 en NNN opnieuw."
        )

    # ==================================================
    # PROJECTGEGEVENS
    # ==================================================

    st.divider()
    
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

        from datetime import date
        
        datum = st.date_input(
            "Datum",
            value=project.get("datum")
        )

        veldwerker = st.text_input(
            "Veldwerker",
            value=project.get("veldwerker") or ""
        )

        from datetime import datetime
        
        starttijd = st.time_input(
            "Starttijd",
            value=datetime.strptime(
                project["starttijd"],
                "%H:%M:%S"
            ).time()
        )
        
        eindtijd = st.time_input(
            "Eindtijd",
            value=datetime.strptime(
                project["eindtijd"],
                "%H:%M:%S"
            ).time()
        )

        temperatuur = st.number_input(
            "Temperatuur (°C)",
            value=float(
                project.get("temperatuur") or 0
            ),
            step=0.1
        )

        windsnelheid_opties = [
            "0 - Stil",
            "1 - Zwak",
            "2 - Matig",
            "3 - Vrij krachtig",
            "4 - Sterk",
            "5 - Storm"
        ]
        
        regen_opties = [
            "Geen",
            "Licht",
            "Matig",
            "Hevig"
        ]
        
        # Safe values from database
        windsnelheid_value = project.get("windsnelheid")
        regen_value = project.get("regen")
        
        # Fallbacks for old/missing data
        if windsnelheid_value not in windsnelheid_opties:
            windsnelheid_value = windsnelheid_opties[0]
        
        if regen_value not in regen_opties:
            regen_value = regen_opties[0]
        
        windsnelheid = st.selectbox(
            "Windsnelheid",
            windsnelheid_opties,
            index=windsnelheid_opties.index(windsnelheid_value)
        )
        
        regen = st.selectbox(
            "Regen",
            regen_opties,
            index=regen_opties.index(regen_value)
        )

        st.divider()

        st.subheader("Eindopmerking")

        eindopmerking = st.text_area(
            "",
            value=project.get("eindopmerking") or "",
            height=200
        )

    # ==================================================
    # SOORTGESCHIKTHEID
    # ==================================================
    
    st.divider()
    st.subheader("Soortgeschiktheid")
    
    saved_soorten = project.get("soorten") or {}
    
    soorten_results = {}
    
    for group, species_data in SPECIES_GROUPS.items():
    
        existing_value = saved_soorten.get(group)
    
        suitable_default = bool(existing_value)
    
        suitable = st.toggle(
            f"Is het gebied geschikt voor {group}?",
            value=suitable_default,
            key=f"suitable_{group}"
        )
    
        if not suitable:
            soorten_results[group] = False
            continue
    
        if isinstance(species_data, list):
    
            selected_default = (
                existing_value
                if isinstance(existing_value, list)
                else []
            )
    
            selected = st.multiselect(
                f"Welke soorten binnen {group}?",
                species_data,
                default=selected_default,
                key=f"species_{group}"
            )
    
            soorten_results[group] = selected
    
        elif isinstance(species_data, dict):
    
            group_results = {}
    
            for subcat, species_list in species_data.items():
    
                existing_sub = {}
    
                if isinstance(existing_value, dict):
                    existing_sub = existing_value.get(subcat)
    
                sub_suitable = st.toggle(
                    subcat,
                    value=bool(existing_sub),
                    key=f"toggle_{group}_{subcat}"
                )
    
                if sub_suitable:
    
                    selected = st.multiselect(
                        f"Welke soorten binnen {subcat}?",
                        species_list,
                        default=existing_sub if isinstance(existing_sub, list) else [],
                        key=f"species_{group}_{subcat}"
                    )
    
                    group_results[subcat] = selected
    
                else:
    
                    group_results[subcat] = False
    
            soorten_results[group] = group_results
            

    beschikbare_soortgroepen = []
    
    for group, value in soorten_results.items():
    
        if value is True:
    
            beschikbare_soortgroepen.append(group)
    
        elif isinstance(value, list):
    
            beschikbare_soortgroepen.extend(value)
    
        elif isinstance(value, dict):
    
            for subvalue in value.values():
    
                if isinstance(subvalue, list):
    
                    beschikbare_soortgroepen.extend(subvalue)
    
    # remove duplicates
    beschikbare_soortgroepen = sorted(
        list(set(beschikbare_soortgroepen))
    )
    
    photo_updates = []
    new_photos = []
    
    if selected_status == "completed":
        # ================================================
        # FOTO'S
        # ================================================
        
        st.divider()
        st.subheader("Foto's")
        
        photo_updates = []
        new_photos = []
        
        try:
        
            fotos = (
                supabase
                .table("new_app_quickscan_fotos")
                .select("*")
                .eq("quickscan_id", project_id)
                .order("aangemaakt_op")
                .execute()
            )
        
            if not fotos.data:
                st.info("Geen foto's gevonden.")
        
            else:
        
                for foto in fotos.data:
        
                    st.markdown("---")
        
                    col1, col2 = st.columns([2, 1])
        
                    with col1:
        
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
        
                        except Exception as e:
        
                            st.warning(
                                f"Foto laden mislukt: {e}"
                            )
        
                    with col2:
                    
                        beschrijving = st.text_input(
                            "Beschrijving",
                            value=foto.get("beschrijving") or "",
                            key=f"beschrijving_{foto['id']}"
                        )
                    
                    
                        saved_species = foto.get("soortgroep")
                    
                        if not saved_species:
                            saved_species = []
                    
                        elif isinstance(saved_species, str):
                    
                            try:
                                saved_species = json.loads(saved_species)
                    
                            except Exception:
                                saved_species = [saved_species]
                    
                        if not isinstance(saved_species, list):
                            saved_species = []
                    
                        for species in saved_species:
                    
                            if species not in beschikbare_soortgroepen:
                                beschikbare_soortgroepen.append(species)
                    
                        beschikbare_soortgroepen = sorted(
                            list(set(beschikbare_soortgroepen))
                        )
                    
                        soortgroep = st.multiselect(
                            "Soorten",
                            options=beschikbare_soortgroepen,
                            default=saved_species,
                            key=f"soortgroep_{foto['id']}"
                        )
                    
                        vervang_foto = st.file_uploader(
                            "Vervang foto",
                            type=["jpg", "jpeg", "png"],
                            key=f"replace_{foto['id']}"
                        )
        
                        verwijderen = st.checkbox(
                            "Foto verwijderen",
                            key=f"delete_{foto['id']}"
                        )
        
                        photo_updates.append({
                            "id": foto["id"],
                            "foto_pad": foto["foto_pad"],
                            "beschrijving": beschrijving,
                            "soortgroep": soortgroep,
                            "new_file": vervang_foto,
                            "delete": verwijderen
                        })
        
        except Exception as e:
        
            st.warning(
                f"Foto's konden niet worden opgehaald: {e}"
            )
        
        # ================================================
        # NIEUWE FOTO'S
        # ================================================
        
        st.markdown("---")
        st.subheader("Nieuwe foto's toevoegen")
        
        uploaded_new_photos = st.file_uploader(
            "Selecteer foto's",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True
        )
        
        if uploaded_new_photos:
        
            for file in uploaded_new_photos:
        
                beschrijving = st.text_input(
                    f"Beschrijving - {file.name}",
                    key=f"new_desc_{file.name}"
                )
        
                soortgroep = st.multiselect(
                    f"Soorten - {file.name}",
                    beschikbare_soortgroepen,
                    key=f"new_species_{file.name}"
                )
        
                new_photos.append({
                    "file": file,
                    "beschrijving": beschrijving,
                    "soortgroep": soortgroep
                })



    # ==================================================
    # OPSLAAN
    # ==================================================

    st.divider()

    if st.button(
        "💾 Alles opslaan",
        use_container_width=True,
        type="primary"
    ):

        import uuid
        if selected_status == "completed":
            # ==========================================
            # FOTO'S BIJWERKEN
            # ==========================================
            
            for photo in photo_updates:
            
                try:
            
                    if photo["delete"]:
            
                        supabase.storage \
                            .from_("new_app") \
                            .remove([photo["foto_pad"]])
            
                        supabase.table(
                            "new_app_quickscan_fotos"
                        ).delete().eq(
                            "id",
                            photo["id"]
                        ).execute()
            
                        continue
            
                    if photo["new_file"]:
            
                        supabase.storage \
                            .from_("new_app") \
                            .upload(
                                photo["foto_pad"],
                                photo["new_file"].getvalue(),
                                file_options={
                                    "content-type":
                                    photo["new_file"].type,
                                    "x-upsert": "true"
                                }
                            )
            
                    supabase.table(
                        "new_app_quickscan_fotos"
                    ).update({
                        "beschrijving":
                            photo["beschrijving"],
            
                        "soortgroep":
                            photo["soortgroep"]
                    }).eq(
                        "id",
                        photo["id"]
                    ).execute()
            
                except Exception as photo_error:
            
                    st.warning(
                        f"Foto update mislukt: {photo_error}"
                    )
            
            # ==========================================
            # NIEUWE FOTO'S OPSLAAN
            # ==========================================
            
            for photo in new_photos:
            
                try:
            
                    extension = (
                        photo["file"]
                        .name
                        .split(".")[-1]
                    )
            
                    storage_path = (
                        f"quickscan/fotos/"
                        f"{uuid.uuid4()}.{extension}"
                    )
            
                    supabase.storage \
                        .from_("new_app") \
                        .upload(
                            storage_path,
                            photo["file"].getvalue(),
                            file_options={
                                "content-type":
                                photo["file"].type
                            }
                        )
            
                    supabase.table(
                        "new_app_quickscan_fotos"
                    ).insert({
                        "quickscan_id":
                            project_id,
            
                        "foto_pad":
                            storage_path,
            
                        "beschrijving":
                            photo["beschrijving"],
            
                        "soortgroep":
                            photo["soortgroep"]
                    }).execute()
            
                except Exception as photo_error:
            
                    st.warning(
                        f"Nieuwe foto opslaan mislukt: {photo_error}"
                    )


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
                    opdrachtgever_email,

                "soorten": soorten_results,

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
            if geometry_changed:

                st.info(
                    "Nieuwe geometrie gedetecteerd. Natura2000 en NNN worden bijgewerkt."
                )
            
    
                with st.spinner(
                    "Natura2000 en NNN opnieuw berekenen..."
                ):
            
                    geojson_to_save = (
                        edited_geojson
                        if edited_geojson
                        else current_geojson
                    )
                    
                    natura_result = (
                        voer_gis_analyse_natura2000_edit(
                            geojson_to_save
                        )
                    )
            
                    natura_html = natura_result["html"]
                    natura_table = natura_result["table"]
            
                    natura_html_path = (
                        f"quickscan/html/"
                        f"{project_id}_natura2000.html"
                    )
            
                    supabase.storage \
                        .from_("new_app") \
                        .upload(
                            natura_html_path,
                            natura_html.encode("utf-8"),
                            file_options={
                                "content-type": "text/html",
                                "x-upsert": "true"
                            }
                        )
            
                    # --------------------------------------
                    # NNN
                    # --------------------------------------
            
                    nnn_result = (
                        voer_gis_analyse_nnn_edit(
                            geojson_to_save
                        )
                    )
            
                    nnn_html = nnn_result["html"]
                    nnn_table = nnn_result["table"]
            
                    nnn_html_path = (
                        f"quickscan/html/"
                        f"{project_id}_nnn.html"
                    )
            
                    supabase.storage \
                        .from_("new_app") \
                        .upload(
                            nnn_html_path,
                            nnn_html.encode("utf-8"),
                            file_options={
                                "content-type": "text/html",
                                "x-upsert": "true"
                            }
                        )
            
                    supabase.table(
                        "new_app_quickscan"
                    ).update({
            
                        "nnn_html_path":
                            nnn_html_path,
            
                        "natura2000_html_path":
                            natura_html_path,
            
                        "nnn_data":
                            nnn_table.to_dict(
                                orient="records"
                            ),
            
                        "natura2000_data":
                            natura_table.to_dict(
                                orient="records"
                            )
            
                    }).eq(
                        "id",
                        project_id
                    ).execute()
            
                    st.success(
                        "✅ Natura2000 en NNN opnieuw berekend."
                    )





        except Exception as e:

            st.error(
                f"Opslaan mislukt: {e}"
            )
    # if st.session_state.get(
    #     "needs_recalculation",
    #     False
    # ):
    #     st.info(
    #         "Klik nu op '🔄 Natura2000 en NNN opnieuw berekenen' om de analyses met de nieuwe geometrie uit te voeren."
    #     )
    #     if st.button(
    #         "🔄 Natura2000 en NNN opnieuw berekenen",
    #         use_container_width=True
    #     ):
        
            # with st.spinner(
            #     "Natura2000 en NNN opnieuw berekenen..."
            # ):
        
            #     geojson_to_save = (
            #         edited_geojson
            #         if edited_geojson
            #         else current_geojson
            #     )
                
            #     natura_result = (
            #         voer_gis_analyse_natura2000_edit(
            #             geojson_to_save
            #         )
            #     )
        
            #     natura_html = natura_result["html"]
            #     natura_table = natura_result["table"]
        
            #     natura_html_path = (
            #         f"quickscan/html/"
            #         f"{project_id}_natura2000.html"
            #     )
        
            #     supabase.storage \
            #         .from_("new_app") \
            #         .upload(
            #             natura_html_path,
            #             natura_html.encode("utf-8"),
            #             file_options={
            #                 "content-type": "text/html",
            #                 "x-upsert": "true"
            #             }
            #         )
        
            #     # --------------------------------------
            #     # NNN
            #     # --------------------------------------
        
            #     nnn_result = (
            #         voer_gis_analyse_nnn_edit(
            #             geojson_to_save
            #         )
            #     )
        
            #     nnn_html = nnn_result["html"]
            #     nnn_table = nnn_result["table"]
        
            #     nnn_html_path = (
            #         f"quickscan/html/"
            #         f"{project_id}_nnn.html"
            #     )
        
            #     supabase.storage \
            #         .from_("new_app") \
            #         .upload(
            #             nnn_html_path,
            #             nnn_html.encode("utf-8"),
            #             file_options={
            #                 "content-type": "text/html",
            #                 "x-upsert": "true"
            #             }
            #         )
        
            #     supabase.table(
            #         "new_app_quickscan"
            #     ).update({
        
            #         "nnn_html_path":
            #             nnn_html_path,
        
            #         "natura2000_html_path":
            #             natura_html_path,
        
            #         "nnn_data":
            #             nnn_table.to_dict(
            #                 orient="records"
            #             ),
        
            #         "natura2000_data":
            #             natura_table.to_dict(
            #                 orient="records"
            #             )
        
            #     }).eq(
            #         "id",
            #         project_id
            #     ).execute()
        
            #     st.success(
            #         "✅ Natura2000 en NNN opnieuw berekend."
            #     )
