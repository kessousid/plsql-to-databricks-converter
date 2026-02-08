CREATE OR REPLACE PROCEDURE process_orders IS
    CURSOR c_orders IS
        SELECT order_id, customer_id, order_total
        FROM orders
        WHERE status = 'PENDING'
        ORDER BY order_date;

    v_discount NUMBER;
BEGIN
    FOR rec IN c_orders LOOP
        IF rec.order_total > 1000 THEN
            v_discount := rec.order_total * 0.1;
        ELSE
            v_discount := 0;
        END IF;

        UPDATE orders
        SET discount = v_discount,
            status = 'PROCESSED'
        WHERE order_id = rec.order_id;

        DBMS_OUTPUT.PUT_LINE('Order ' || rec.order_id || ' processed, discount: ' || v_discount);
    END LOOP;

    COMMIT;
END process_orders;
/
