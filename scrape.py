import cloudscraper
import json
import tqdm
import time
scraper = cloudscraper.create_scraper()  # returns a CloudScraper instance

def fetch_course_page(course_code: str, year: int = 2025) -> str:
    resp = scraper.get(f"https://www.handbook.unsw.edu.au/undergraduate/courses/{year}/{course_code}?year={year}")
    if resp.status_code != 200:
        # wait for user to resume
        print(f"Status code: {resp.status_code}")
        input("Request failed. Press Enter to retry...")
        return fetch_course_page(course_code, year)

    return resp.text


def resp_to_json(resp):
    delim = '''<script id="__NEXT_DATA__" type="application/json">'''
    json_part = resp.split(delim)[1].split('</script>')[0]
    return json.loads(json_part)


def parse_course_data(data: dict) -> dict:
    try:
        # Navigate to the main content object containing course details
        content = data['props']['pageProps']['pageContent']
    except (KeyError, TypeError) as e:
        print(e)
        return {}


    learning_outcomes = [
        item.get('description')
        for item in content.get('unit_learning_outcomes', [])
    ]

    assessment_groups = content.get('hb_assessments', [])
    if not assessment_groups:
        assessments = {}
    else:
        parsed_groups = {}

        for group in assessment_groups:
            delivery_variation = group.get('delivery_variation', {})
            group_name = delivery_variation.get('name', 'Unknown Variation')
            # seems to be exclusively summer programs which i dont care about
            if "Intensive" in group_name:
                continue

            assessments_in_group = []
            for item in group.get('assessments', []):
                learning_outcomes = [
                    lo.get('value') for lo in item.get('learning_outcomes', [])
                ]
                assessment_details = {
                    'id': item.get('assessment_id'),
                    'name': item.get('assessment_name'),
                    'type': item.get('assessment_type', {}).get('label'),
                    'weighting_percent': int(item.get('weighting', 0)),
                    'task_type': item.get('individual', {}).get('label'),
                    'description': item.get('description'),
                    # dont care
                    #'linked_learning_outcomes': sorted(learning_outcomes) 
                }
                assessments_in_group.append(assessment_details)
            assessments_in_group.sort(key=lambda a: (a['id'] is None, a['id']))
            if assessments_in_group:
                parsed_groups[group_name] = assessments_in_group
        assessments = parsed_groups

    exclusions = [
        f"{ex.get('assoc_code')} - {ex.get('assoc_title')}"
        for ex in content.get('exclusion', [])
    ]
    
    fees_data = content.get('offering_detail', {}).get('fees', {})
    fees = {
        'commonwealth_supported_aud': fees_data.get('fees_commonwealth'),
        'domestic_full_fee_aud': fees_data.get('fees_domestic'),
        'international_full_fee_aud': fees_data.get('fees_international')
    }

    course_info = {
        'course_code': content.get('cl_code'),
        'course_title': content.get('title'),
        'description': content.get('description'),
        # 'credit_points': content.get('credit_points'),
        'faculty': content.get('parent_academic_org', {}).get('value'),
        'school': content.get('academic_org', {}).get('value'),
        # 'offering_terms': content.get('offering_detail', {}).get('offering_terms'),
        # 'course_outline_url': content.get('course_outline_url'),
        'exclusions': exclusions,
        #'learning_outcomes': learning_outcomes,
        'assessments': assessments,
        'fees': fees.get('commonwealth_supported_aud', 0)
    }

    return course_info

if __name__ == "__main__":
    # acquired by copying the json returned by the course search page backend calls + jq '.data.results[].code' out.json
    gen_eds_25t3 = ["ACTL4305","ARTS1011","ARTS1031","ARTS1062","ARTS1122","ARTS1190","ARTS1211","ARTS1241","ARTS1362","ARTS1451","ARTS1453","ARTS1481","ARTS1511","ARTS1570","ARTS1631","ARTS1661","ARTS1691","ARTS1753","ARTS1780","ARTS1811","ARTS1900","ARTS2019","ARTS2035","ARTS2036","ARTS2063","ARTS2120","ARTS2125","ARTS2150","ARTS2212","ARTS2213","ARTS2242","ARTS2243","ARTS2272","ARTS2278","ARTS2285","ARTS2289","ARTS2362","ARTS2363","ARTS2383","ARTS2451","ARTS2455","ARTS2462","ARTS2469","ARTS2550","ARTS2570","ARTS2631","ARTS2661","ARTS2690","ARTS2751","ARTS2813","ARTS2817","ARTS2818","ARTS2871","ARTS2874","ARTS2909","ARTS3025","ARTS3064","ARTS3066","ARTS3100","ARTS3289","ARTS3292","ARTS3367","ARTS3456","ARTS3480","ARTS3510","ARTS3571","ARTS3633","ARTS3661","ARTS3664","ATSI1012","ATSI2011","AVIA2025","BENV2001","CDEV2000","CDEV3000","CDEV3001","CDEV3012","CDEV3200","CDEV3300","CDEV3400","CDEV3500","CHEM1011","CHEM1021","CHEM1777","CLIM1001","COMM1040","COMM2000","COMM3030","COMP6447","CRIM1010","CRIM1011","CVEN4705","DART1110","DART1120","DART1121","DART1130","DART1131","DART1140","DART1150","DART1191","DART1210","DART1220","DART1230","DART1240","DART1260","DART1351","DART2252","DART2341","DART3320","DART3340","DDES1150","DDES1200","ECON1101","EDST1101","EDST2070","ENGG1200","ENGG1811","FINS2615","GENC3004","GENE1500","GENL0252","GENL1022","GENS0401","GENS2025","GENY0001","HUMS1005","HUMS1008","HUMS2006","INFS1602","INFS2602","INFS2604","INFS2702","MARK2012","MARK3085","MARK3087","MDIA1007","MDIA1091","MDIA2093","MDIA2094","MDIA2096","MGMT2726","MINE1010","MINE8710","MINE8950","MMAN1130","MUSC2115","MUSC2116","MUSC2706","PHCM1001","PHYS1110","PHYS1160","PSYC1025","PSYC1028","PSYC1029","PSYC2101","SOCW1004","SOSS1001","SOSS3008"]
    comp_25t3 = ["AVIA3610","BINF2010","BINF3020","COMP1939","COMP3153","COMP3161","COMP3331","COMP3411","COMP3421","COMP3431","COMP3601","COMP3901","COMP3902","COMP4161","COMP4336","COMP4418","COMP4920","COMP4951","COMP4952","COMP4953","COMP4961","COMP4962","COMP4963","COMP6080","COMP6445","COMP6845","COMP9242","COMP9301","COMP9302","COMP9313","COMP9319","COMP9321","COMP9417","COMP9447","COMP9517","INFS1602","INFS1701","INFS2101","INFS2602","INFS2603","INFS2604","INFS2822","INFS3020","INFS3202","INFS3303","INFS3605","INFS3701","INFS3703","INFS3830","INFS3922","INFS4802","MATH3361","MATH3411","SENG2011","SENG3994"]
    save_file = "results.jsonl"


    for course_code in tqdm.tqdm(gen_eds_25t3, desc="Processing courses"):
        course_page = fetch_course_page(course_code)
        # could go faster
        time.sleep(0.1)
        if course_page:
            json_data = resp_to_json(course_page)
            parsed_data = parse_course_data(json_data)

            with open(save_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(parsed_data, ensure_ascii=False) + "\n")