
    def _on_person_left(self, event: Event) -> list[Effect]:
              st = self._state
              if not st.person_present:
                            return []
                        st.person_present = False
        st.left_at = event.timestamp
        return []

    def _on_conversation_started(self, event: Event) -> list[Effect]:
              self._state.conversation_active = True
        return []

    def _on_conversation_ended(self, event: Event) -> list[Effect]:
              self._state.conversation_active = False
        return []

    def _on_meeting_started(self, event: Event) -> list[Effect]:
              self._state.meeting_active = True
        return []

    def _on_meeting_ended(self, event: Event) -> list[Effect]:
              self._state.meeting_active = False
        return []

    def _on_tick(self, event: Event) -> list[Effect]:
              st = self._state
        if st.left_at is None or st.farewelled:
                      return []
                  if (event.timestamp - st.left_at) < self._absence_timeout_s:
                                return []
                            if st.busy:
                                          return []
                                      st.farewelled = True
        st.left_at = None
        return [
                      Effect(SPEECH, FAREWELL, "人员离开满10秒，由TICK触发确认离场并送客"),
        ]
