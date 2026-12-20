import yaml
import os

class SkillLoader:
    def __init__(self, base_path="agente_reposicion_mvp/skills"):
        self.base_path = base_path

    def load_skill(self, skill_name):
        skill_dir = os.path.join(self.base_path, skill_name)
        with open(os.path.join(skill_dir, "SKILL.md"), "r") as f:
            content = f.read()
            # Simplificación: split por ---
            parts = content.split("---")
            frontmatter = yaml.safe_load(parts[1])
            body = parts[2].strip()
        return {"metadata": frontmatter, "body": body}

    def load_reference(self, skill_name, ref_name):
        ref_path = os.path.join(self.base_path, skill_name, "references", ref_name)
        with open(ref_path, "r") as f:
            return f.read()
