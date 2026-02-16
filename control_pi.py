# ==========================
# CONTROL PI INCREMENTAL
# ==========================

class PIIncremental:

    def __init__(self):
        self.q0 = 0.0
        self.q1 = 0.0

        self.e0 = 0.0
        self.e1 = 0.0
        self.u  = 0.0
        self.u1 = 0.0

    def set_gains(self, q0, q1):
        self.q0 = q0
        self.q1 = q1
        self.reset()

    def reset(self):
        self.e0 = self.e1 = 0.0
        self.u  = self.u1 = 0.0

    def update(self, ref, y, duty_max):
        # error actual
        self.e1 = self.e0
        self.e0 = ref - y

        # ecuación incremental
        u_raw = self.u1 + self.q0*self.e0 + self.q1*self.e1

        # saturación
        u_sat = max(0.0, min(duty_max, u_raw))

        # anti-windup
        if not ((u_sat >= duty_max and self.e0 > 0) or
                (u_sat <= 0 and self.e0 < 0)):
            self.u1 = u_sat

        self.u = u_sat
        return self.u
# ==========================
# CONTROL PI INCREMENTAL
# ==========================

class PIIncremental:

    def __init__(self):
        self.q0 = 0.0
        self.q1 = 0.0

        self.e0 = 0.0
        self.e1 = 0.0
        self.u  = 0.0
        self.u1 = 0.0

    def set_gains(self, q0, q1):
        self.q0 = q0
        self.q1 = q1
        self.reset()

    def reset(self):
        self.e0 = self.e1 = 0.0
        self.u  = self.u1 = 0.0

    def update(self, ref, y, duty_max):
        # error actual
        self.e1 = self.e0
        self.e0 = ref - y

        # ecuación incremental
        u_raw = self.u1 + self.q0*self.e0 + self.q1*self.e1

        # saturación
        u_sat = max(0.0, min(duty_max, u_raw))

        # anti-windup
        if not ((u_sat >= duty_max and self.e0 > 0) or
                (u_sat <= 0 and self.e0 < 0)):
            self.u1 = u_sat

        self.u = u_sat
        return self.u
